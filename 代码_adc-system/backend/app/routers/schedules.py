# -*- coding: utf-8 -*-
"""排班管理：时段即预约资源，UC1 规则 4 的结构基础。

占用率 = 已产生预约的排班时段 ÷ 总排班时段，对应案例「提高人力利用率」诉求。
"""
from datetime import date, datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import get_current, require_menu

router = APIRouter(prefix="/api/schedules", tags=["09 排班"])


def _next_id(db: Session, prefix: str, width: int) -> str:
    cur = db.execute(text("SELECT MAX(schedule_id) FROM t_schedule")).scalar()
    n = int(cur[len(prefix):]) + 1 if cur else 1
    return f"{prefix}{n:0{width}d}"


def _create(db: Session, eid: str, cid: str, d: date, st: datetime, et: datetime) -> Optional[str]:
    """插入一条排班；与同一员工同日已有排班重叠则跳过并返回 None。"""
    overlap = db.execute(text("""
        SELECT schedule_id FROM t_schedule
        WHERE employee_id=:e AND work_date=:d
          AND start_time < :et AND end_time > :st
    """), {"e": eid, "d": d, "st": st, "et": et}).scalar()
    if overlap:
        return None
    sid = _next_id(db, "S", 5)
    db.execute(text("""
        INSERT INTO t_schedule (schedule_id, employee_id, clinic_id, work_date, start_time, end_time)
        VALUES (:s, :e, :c, :d, :st, :et)
    """), {"s": sid, "e": eid, "c": cid, "d": d, "st": st, "et": et})
    return sid


@router.get("", summary="排班查询")
def list_schedules(employee_id: Optional[str] = None, clinic_id: Optional[str] = None,
                   date_from: Optional[date] = None, date_to: Optional[date] = None,
                   page: int = 1, size: int = 100,
                   db: Session = Depends(get_db), _=Depends(get_current)):
    conds, params = ["1=1"], {"off": (page - 1) * size, "lim": size}
    if employee_id:
        conds.append("s.employee_id = :e"); params["e"] = employee_id
    if clinic_id:
        conds.append("s.clinic_id = :c"); params["c"] = clinic_id
    if date_from:
        conds.append("s.work_date >= :d1"); params["d1"] = date_from
    if date_to:
        conds.append("s.work_date <= :d2"); params["d2"] = date_to
    where = " AND ".join(conds)
    total = db.execute(text(f"SELECT COUNT(*) FROM t_schedule s WHERE {where}"), params).scalar()
    rows = db.execute(text(f"""
        SELECT s.*, e.name AS doctor_name,
               (SELECT COUNT(*) FROM t_appointment a
                 WHERE a.schedule_id=s.schedule_id AND a.cancel_flag=0) AS booked
        FROM t_schedule s JOIN t_employee e ON e.employee_id=s.employee_id
        WHERE {where} ORDER BY s.work_date, s.start_time LIMIT :off, :lim
    """), params).mappings().all()
    return {"total": total, "page": page, "size": size, "items": rows}


class SlotIn(BaseModel):
    start: str = Field(..., description="HH:MM，如 09:00")
    end: str = Field(..., description="HH:MM，如 12:00")


class ScheduleIn(BaseModel):
    employee_id: str
    clinic_id: str
    work_date: date
    start: str
    end: str


@router.post("", summary="新增单条排班（重叠校验）")
def create_schedule(body: ScheduleIn, db: Session = Depends(get_db),
                    _=Depends(require_menu("employee"))):
    try:
        st = datetime.strptime(f"{body.work_date} {body.start}", "%Y-%m-%d %H:%M")
        et = datetime.strptime(f"{body.work_date} {body.end}", "%Y-%m-%d %H:%M")
    except ValueError:
        raise HTTPException(400, "时间格式应为 HH:MM")
    if et <= st:
        raise HTTPException(400, "结束时间必须晚于开始时间")
    sid = _create(db, body.employee_id, body.clinic_id, body.work_date, st, et)
    if not sid:
        raise HTTPException(409, "该员工当日此时段已有排班，不可重叠（UC1 规则 4 的前置）")
    db.commit()
    return {"schedule_id": sid, "msg": "排班已新增"}


class GenerateIn(BaseModel):
    employee_ids: list[str] = Field(..., description="批量排班的员工")
    clinic_id: str
    date_from: date
    date_to: date
    weekdays: list[int] = Field([0, 2, 4], description="0=周一 … 6=周日")
    slots: list[SlotIn] = Field(default_factory=lambda: [SlotIn(start="09:00", end="12:00"),
                                                         SlotIn(start="14:00", end="17:00")])


@router.post("/generate", summary="批量生成排班（按周几 + 时段）")
def generate(body: GenerateIn, db: Session = Depends(get_db),
             _=Depends(require_menu("employee"))):
    if body.date_to < body.date_from:
        raise HTTPException(400, "结束日期不能早于开始日期")
    if (body.date_to - body.date_from).days > 366:
        raise HTTPException(400, "一次最多生成一年排班")
    created, skipped = 0, 0
    d = body.date_from
    while d <= body.date_to:
        if d.weekday() in body.weekdays:
            for eid in body.employee_ids:
                for sl in body.slots:
                    st = datetime.strptime(f"{d} {sl.start}", "%Y-%m-%d %H:%M")
                    et = datetime.strptime(f"{d} {sl.end}", "%Y-%m-%d %H:%M")
                    if et <= st:
                        continue
                    if _create(db, eid, body.clinic_id, d, st, et):
                        created += 1
                    else:
                        skipped += 1
        d += timedelta(days=1)
    db.commit()
    return {"created": created, "skipped_overlap": skipped}


@router.delete("/{sid}", summary="删除排班（已有预约则拒绝）")
def delete_schedule(sid: str, db: Session = Depends(get_db),
                    _=Depends(require_menu("employee"))):
    used = db.execute(text("""
        SELECT COUNT(*) FROM t_appointment WHERE schedule_id=:s AND cancel_flag=0
    """), {"s": sid}).scalar()
    if used:
        raise HTTPException(400, f"该时段已有 {used} 条预约，删除会破坏 UC1 排班校验")
    db.execute(text("DELETE FROM t_schedule WHERE schedule_id=:s"), {"s": sid})
    db.commit()
    return {"msg": "已删除"}


@router.get("/usage", summary="排班占用率分析（人力利用率）")
def usage(quarter: str = "2026Q3", db: Session = Depends(get_db), _=Depends(get_current)):
    year, q = int(quarter[:4]), int(quarter[-1])
    m1 = (q - 1) * 3 + 1
    d1 = date(year, m1, 1)
    d2 = date(year + (1 if m1 == 10 else 0), (m1 + 3) % 12 or 12, 1) - timedelta(days=1)

    rows = db.execute(text("""
        SELECT s.employee_id, e.name AS doctor_name,
               COUNT(*) AS slot_cnt,
               SUM(CASE WHEN a.booked > 0 THEN 1 ELSE 0 END) AS used_cnt,
               ROUND(SUM(CASE WHEN a.booked > 0 THEN 1 ELSE 0 END) / COUNT(*) * 100, 1) AS usage_rate
        FROM t_schedule s
        JOIN t_employee e ON e.employee_id = s.employee_id
        LEFT JOIN (SELECT schedule_id, COUNT(*) AS booked FROM t_appointment
                    WHERE cancel_flag = 0 GROUP BY schedule_id) a ON a.schedule_id = s.schedule_id
        WHERE s.work_date BETWEEN :d1 AND :d2
        GROUP BY s.employee_id, e.name
        ORDER BY usage_rate DESC
    """), {"d1": d1, "d2": d2}).mappings().all()
    return {"quarter": quarter, "definition": "已产生预约的排班时段 ÷ 总排班时段", "items": rows}
