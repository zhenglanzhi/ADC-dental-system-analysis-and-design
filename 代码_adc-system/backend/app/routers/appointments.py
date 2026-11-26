# -*- coding: utf-8 -*-
"""UC1 预约登记 / UC3 到诊与爽约取消。

核心是 UC1 业务规则 4：预约时段必须落在该牙医的排班时段内，
且同一牙医同一时段不可重复占用（t_appointment.schedule_id 外键落地）。
"""
from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import get_current, require_menu

router = APIRouter(prefix="/api/appointments", tags=["04 预约与到诊"])

STATUS_SQL = """CASE WHEN a.visited=1 THEN 'visited'
                      WHEN a.no_show=1 THEN 'no_show'
                      WHEN a.cancel_flag=1 THEN 'cancel'
                      ELSE 'pending' END"""


class ApptIn(BaseModel):
    patient_id: str = Field(..., description="患者编号，可由 UC2 建档后取得")
    employee_id: str = Field(..., description="牙医工号")
    clinic_id: str = Field(..., description="就诊诊所")
    appt_time: datetime = Field(..., description="预约日期时间，须落在该牙医排班时段内")
    schedule_id: Optional[str] = Field(None, description="不传则按排班自动匹配")


def _next_id(db: Session, table: str, col: str, prefix: str, width: int) -> str:
    cur = db.execute(text(f"SELECT MAX({col}) FROM {table}")).scalar()
    n = int(cur[len(prefix):]) + 1 if cur else 1
    return f"{prefix}{n:0{width}d}"


def _appt_row(db: Session, aid: str) -> dict:
    row = db.execute(text(f"""
        SELECT a.*, {STATUS_SQL} AS status,
               p.name AS patient_name, p.phone AS patient_phone,
               e.name AS doctor_name, s.start_time, s.end_time
        FROM t_appointment a
        JOIN t_patient p ON p.patient_id = a.patient_id
        JOIN t_employee e ON e.employee_id = a.employee_id
        LEFT JOIN t_schedule s ON s.schedule_id = a.schedule_id
        WHERE a.appt_id = :aid
    """), {"aid": aid}).mappings().first()
    if not row:
        raise HTTPException(404, "预约不存在")
    return row


@router.get("", summary="预约列表（按日期 / 诊所 / 牙医 / 状态）")
def list_appointments(
    date_from: Optional[date] = Query(None, description="起始日期，默认今天"),
    date_to: Optional[date] = Query(None, description="截止日期，默认起始日期 +6 天"),
    clinic_id: Optional[str] = None,
    employee_id: Optional[str] = None,
    status: Optional[str] = Query(None, description="pending / visited / no_show / cancel"),
    keyword: str = "",
    page: int = 1, size: int = 20,
    db: Session = Depends(get_db), _=Depends(get_current),
):
    d1 = date_from or date.today()
    d2 = date_to or d1
    conds = ["DATE(a.appt_time) BETWEEN :d1 AND :d2"]
    params: dict = {"d1": d1, "d2": d2, "off": (page - 1) * size, "lim": size}
    if clinic_id:
        conds.append("a.clinic_id = :cid"); params["cid"] = clinic_id
    if employee_id:
        conds.append("a.employee_id = :eid"); params["eid"] = employee_id
    if status:
        conds.append(f"({STATUS_SQL}) = :st"); params["st"] = status
    if keyword.strip():
        conds.append("(p.name LIKE :kw OR p.phone LIKE :kw OR a.appt_id LIKE :kw)")
        params["kw"] = f"%{keyword.strip()}%"
    where = " AND ".join(conds)

    total = db.execute(text(f"""
        SELECT COUNT(*) FROM t_appointment a JOIN t_patient p ON p.patient_id=a.patient_id WHERE {where}
    """), params).scalar()
    rows = db.execute(text(f"""
        SELECT a.appt_id, a.appt_time, a.clinic_id, a.employee_id, a.patient_id,
               {STATUS_SQL} AS status, a.cancel_reason,
               p.name AS patient_name, p.phone AS patient_phone, e.name AS doctor_name
        FROM t_appointment a
        JOIN t_patient p ON p.patient_id = a.patient_id
        JOIN t_employee e ON e.employee_id = a.employee_id
        WHERE {where}
        ORDER BY a.appt_time LIMIT :off, :lim
    """), params).mappings().all()
    return {"total": total, "page": page, "size": size, "items": rows}


@router.get("/slots", summary="查某牙医某日可约时段（依据排班）")
def slots(employee_id: str, work_date: date, db: Session = Depends(get_db), _=Depends(get_current)):
    rows = db.execute(text("""
        SELECT s.schedule_id, s.clinic_id, s.start_time, s.end_time,
               (SELECT COUNT(*) FROM t_appointment a
                 WHERE a.schedule_id = s.schedule_id AND a.cancel_flag = 0) AS booked
        FROM t_schedule s
        WHERE s.employee_id = :eid AND s.work_date = :d
        ORDER BY s.start_time
    """), {"eid": employee_id, "d": work_date}).mappings().all()
    return {"employee_id": employee_id, "work_date": work_date,
            "slots": [{**r, "available": r["booked"] == 0} for r in rows]}


@router.post("", summary="新建预约（UC1，含排班与冲突三重校验）")
def create_appointment(body: ApptIn, db: Session = Depends(get_db),
                       user: dict = Depends(require_menu("appointment"))):
    # 1) 患者存在
    if not db.execute(text("SELECT 1 FROM t_patient WHERE patient_id=:p"),
                      {"p": body.patient_id}).scalar():
        raise HTTPException(400, "患者不存在，请先在 UC2 完成建档")
    # 2) 牙医存在且岗位为牙医
    doc = db.execute(text("SELECT name, position FROM t_employee WHERE employee_id=:e"),
                     {"e": body.employee_id}).mappings().first()
    if not doc:
        raise HTTPException(400, "牙医不存在")
    if "牙医" not in (doc["position"] or ""):
        raise HTTPException(400, f"{doc['name']} 的岗位是「{doc['position']}」，不能作为接诊牙医")

    # 3) 业务规则 4：时段必须落在该牙医排班内
    sch = db.execute(text("""
        SELECT schedule_id, clinic_id FROM t_schedule
        WHERE employee_id = :e AND work_date = :d
          AND start_time <= :t AND end_time > :t
        LIMIT 1
    """), {"e": body.employee_id, "d": body.appt_time.date(), "t": body.appt_time}).mappings().first()
    if not sch:
        raise HTTPException(400, "所选时间不在该牙医排班时段内（UC1 业务规则 4）")
    if body.clinic_id and sch["clinic_id"] != body.clinic_id:
        raise HTTPException(400, f"该牙医当日排班在诊所 {sch['clinic_id']}，与所选诊所不一致")
    if body.schedule_id and body.schedule_id != sch["schedule_id"]:
        raise HTTPException(400, "传入的排班号与实际排班不符")

    # 4) 同牙医同时段冲突（未取消即占用）
    busy = db.execute(text("""
        SELECT appt_id FROM t_appointment
        WHERE employee_id = :e AND appt_time = :t AND cancel_flag = 0
    """), {"e": body.employee_id, "t": body.appt_time}).scalar()
    if busy:
        raise HTTPException(409, f"该牙医此时段已被预约占用（{busy}）")

    # 5) 同患者同时段重复预约
    dup = db.execute(text("""
        SELECT appt_id FROM t_appointment
        WHERE patient_id = :p AND appt_time = :t AND cancel_flag = 0
    """), {"p": body.patient_id, "t": body.appt_time}).scalar()
    if dup:
        raise HTTPException(409, f"该患者此时段已有预约（{dup}），不可重复登记")

    aid = _next_id(db, "t_appointment", "appt_id", "A", 5)
    db.execute(text("""
        INSERT INTO t_appointment (appt_id, patient_id, employee_id, clinic_id, schedule_id,
                                   appt_time, visited, no_show, cancel_flag)
        VALUES (:aid, :pid, :eid, :cid, :sid, :t, 0, 0, 0)
    """), {"aid": aid, "pid": body.patient_id, "eid": body.employee_id,
           "cid": sch["clinic_id"], "sid": sch["schedule_id"], "t": body.appt_time})
    db.execute(text("""
        INSERT INTO t_operation_log (log_id, employee_id, action, op_time)
        VALUES (:lid, :eid, :op, NOW())
    """), {"lid": _next_id(db, "t_operation_log", "log_id", "LG", 4),
           "eid": user["employee_id"],
           "op": f"UC1 新建预约 {aid}（患者 {body.patient_id}，牙医 {body.employee_id}）"})
    db.commit()
    return {"appt_id": aid, "schedule_id": sch["schedule_id"],
            "appt_time": body.appt_time, "msg": "预约成功"}


def _ensure_pending(db: Session, aid: str) -> dict:
    row = _appt_row(db, aid)
    if row["status"] != "pending":
        raise HTTPException(400, f"该预约当前状态为「{row['status']}」，不能再变更")
    return row


@router.post("/{aid}/arrive", summary="到诊登记（UC3，自动生成就诊记录）")
def arrive(aid: str, problem_note: str = "", db: Session = Depends(get_db),
           user: dict = Depends(require_menu("visit"))):
    row = _ensure_pending(db, aid)
    vid = _next_id(db, "t_visit_record", "visit_id", "V", 5)
    db.execute(text("UPDATE t_appointment SET visited=1 WHERE appt_id=:a"), {"a": aid})
    db.execute(text("""
        INSERT INTO t_visit_record (visit_id, appt_id, patient_id, employee_id, visit_date, problem_note)
        VALUES (:vid, :aid, :pid, :eid, :d, :note)
    """), {"vid": vid, "aid": aid, "pid": row["patient_id"], "eid": row["employee_id"],
           "d": row["appt_time"].date(), "note": problem_note})
    db.commit()
    return {"visit_id": vid, "msg": "到诊成功，已生成就诊记录"}


@router.post("/{aid}/no-show", summary="登记爽约（UC3）")
def no_show(aid: str, db: Session = Depends(get_db), _=Depends(require_menu("appointment"))):
    _ensure_pending(db, aid)
    db.execute(text("UPDATE t_appointment SET no_show=1 WHERE appt_id=:a"), {"a": aid})
    db.commit()
    return {"msg": "已登记爽约"}


class CancelIn(BaseModel):
    reason: str = Field(..., max_length=200, description="取消原因（必填，UC3）")


@router.post("/{aid}/cancel", summary="取消预约（UC3，与爽约互斥）")
def cancel(aid: str, body: CancelIn, db: Session = Depends(get_db),
           _=Depends(require_menu("appointment"))):
    _ensure_pending(db, aid)
    if not body.reason.strip():
        raise HTTPException(400, "取消原因必填")
    db.execute(text("""
        UPDATE t_appointment
        SET cancel_flag=1, cancel_time=NOW(), cancel_reason=:r
        WHERE appt_id=:a
    """), {"a": aid, "r": body.reason.strip()})
    db.commit()
    return {"msg": "已取消，取消与爽约互斥（visited/no_show 保持 0）"}
