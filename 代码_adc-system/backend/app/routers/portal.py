# -*- coding: utf-8 -*-
"""患者端（微信小程序）接口：手机号 + 出生日期登录，自助预约与取消（UC1 / UC3）。

业务规则与员工端完全一致：
- 预约时段必须落在牙医排班内（UC1 业务规则 4）
- 同一牙医同一时段不可重复占用
- 同一患者同一时段不可重复预约
- 取消原因必填（UC3 业务规则 2）
"""
from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import create_patient_token, get_current_patient

router = APIRouter(prefix="/api/portal", tags=["10 患者端小程序"])


def _next_id(db: Session, table: str, col: str, prefix: str, width: int) -> str:
    cur = db.execute(text(f"SELECT MAX({col}) FROM {table}")).scalar()
    n = int(cur[len(prefix):]) + 1 if cur else 1
    return f"{prefix}{n:0{width}d}"


STATUS_SQL = """CASE WHEN a.visited=1 THEN 'visited'
                      WHEN a.no_show=1 THEN 'no_show'
                      WHEN a.cancel_flag=1 THEN 'cancel'
                      ELSE 'pending' END"""


@router.post("/login", summary="患者登录（手机号 + 出生日期）")
def login(body: dict, db: Session = Depends(get_db)):
    phone = (body.get("phone") or "").strip()
    birth = (body.get("birth_date") or "").strip()
    if not phone or not birth:
        raise HTTPException(400, "请填写手机号和出生日期")
    row = db.execute(text(
        "SELECT patient_id, name, phone FROM t_patient WHERE phone=:p AND birth_date=:b"
    ), {"p": phone, "b": birth}).mappings().first()
    if not row:
        raise HTTPException(401, "手机号或出生日期不正确（须与建档信息一致）")
    return {"token": create_patient_token(row["patient_id"]),
            "patient": {"patient_id": row["patient_id"], "name": row["name"], "phone": row["phone"]}}


@router.get("/me", summary="我的档案（含过敏史）")
def me(user: dict = Depends(get_current_patient), db: Session = Depends(get_db)):
    row = db.execute(text("""
        SELECT patient_id, name, phone, birth_date, bill_address, email,
               CONCAT(emerg_contact_name, ' ', emerg_contact_phone) AS emergency_contact
        FROM t_patient WHERE patient_id = :p
    """), {"p": user["patient_id"]}).mappings().first()
    if not row:
        raise HTTPException(404, "患者不存在")
    allergies = db.execute(text("""
        SELECT a.allergy_id, a.allergy_name
        FROM t_patient_allergy pa JOIN t_allergy a ON a.allergy_id = pa.allergy_id
        WHERE pa.patient_id = :p ORDER BY a.allergy_id
    """), {"p": user["patient_id"]}).mappings().all()
    return {**row, "allergies": allergies}


@router.get("/dentists", summary="牙医列表（含资质，供患者选择）")
def dentists(db: Session = Depends(get_db), _=Depends(get_current_patient)):
    return db.execute(text("""
        SELECT e.employee_id, e.name,
               (SELECT GROUP_CONCAT(q.qual_name) FROM t_dentist_qualification dq
                 JOIN t_qualification q ON q.qual_id=dq.qual_id
                WHERE dq.employee_id=e.employee_id) AS qualifications
        FROM t_employee e WHERE e.position='牙医' ORDER BY e.employee_id
    """)).mappings().all()


@router.get("/clinics", summary="诊所列表（含地址电话，供患者选择）")
def clinics(db: Session = Depends(get_db), _=Depends(get_current_patient)):
    return db.execute(text("""
        SELECT clinic_id, post_address, manager_name, phone
        FROM t_clinic WHERE status='1' ORDER BY clinic_id
    """)).mappings().all()


@router.get("/treatments", summary="治疗项目目录（UC13，患者选拟就诊项目）")
def treatments(db: Session = Depends(get_db), _=Depends(get_current_patient)):
    return db.execute(text("""
        SELECT treat_id, treat_code, treat_name, std_unit_price, category
        FROM t_treatment_catalog WHERE status='1'
        ORDER BY category, treat_id
    """)).mappings().all()


@router.get("/slots", summary="某牙医某日可约时段（依据排班，UC1 规则 4）")
def slots(employee_id: str, work_date: date, db: Session = Depends(get_db),
          _=Depends(get_current_patient)):
    rows = db.execute(text("""
        SELECT s.schedule_id, s.clinic_id, s.start_time, s.end_time,
               (SELECT COUNT(*) FROM t_appointment a
                 WHERE a.schedule_id = s.schedule_id AND a.cancel_flag = 0) AS booked
        FROM t_schedule s
        WHERE s.employee_id = :eid AND s.work_date = :d
        ORDER BY s.start_time
    """), {"eid": employee_id, "d": work_date}).mappings().all()
    return {"slots": [{**r, "available": r["booked"] == 0} for r in rows]}


@router.get("/day-schedules", summary="某日全部牙医排班（按日期挂号）")
def day_schedules(work_date: date, db: Session = Depends(get_db),
                  _=Depends(get_current_patient)):
    rows = db.execute(text("""
        SELECT s.schedule_id, s.clinic_id, s.employee_id, e.name AS dentist_name,
               (SELECT GROUP_CONCAT(q.qual_name) FROM t_dentist_qualification dq
                 JOIN t_qualification q ON q.qual_id=dq.qual_id
                WHERE dq.employee_id=s.employee_id) AS qualifications,
               s.start_time, s.end_time,
               (SELECT COUNT(*) FROM t_appointment a
                 WHERE a.schedule_id=s.schedule_id AND a.cancel_flag=0) AS booked
        FROM t_schedule s JOIN t_employee e ON e.employee_id=s.employee_id
        WHERE s.work_date=:d AND e.position='牙医'
        ORDER BY s.employee_id, s.start_time
    """), {"d": work_date}).mappings().all()
    out = [{
        "schedule_id": r["schedule_id"], "clinic_id": r["clinic_id"],
        "employee_id": r["employee_id"], "dentist_name": r["dentist_name"],
        "qualifications": r["qualifications"],
        "hm": r["start_time"].strftime("%H:%M"),
        "label": f"{r['start_time'].strftime('%H:%M')}-{r['end_time'].strftime('%H:%M')}",
        "available": r["booked"] == 0,
    } for r in rows]
    return {"schedules": out}


class PortalApptIn(BaseModel):
    employee_id: str
    work_date: date
    start_time: str = Field(..., description="HH:MM，须为可约时段")


@router.post("/appointments", summary="患者自助预约（UC1，同一套排班与冲突校验）")
def create(body: PortalApptIn, user: dict = Depends(get_current_patient),
           db: Session = Depends(get_db)):
    pid = user["patient_id"]
    # 1) 时段须在该牙医排班内（UC1 业务规则 4）
    try:
        t = datetime.strptime(body.start_time, "%H:%M").time()
    except ValueError:
        raise HTTPException(400, "时间格式应为 HH:MM")
    # t_schedule.start_time/end_time 为 DATETIME，按完整日期时间比较
    at = datetime.combine(body.work_date, t)
    sch = db.execute(text("""
        SELECT schedule_id, clinic_id FROM t_schedule
        WHERE employee_id = :e AND work_date = :d
          AND start_time <= :at AND end_time > :at LIMIT 1
    """), {"e": body.employee_id, "d": body.work_date, "at": at}).mappings().first()
    if not sch:
        raise HTTPException(400, "所选时间不在该牙医排班时段内")
    # 2) 同牙医同时段冲突
    appt_time = datetime.combine(body.work_date, t)
    busy = db.execute(text("""
        SELECT appt_id FROM t_appointment
        WHERE employee_id=:e AND appt_time=:t AND cancel_flag=0
    """), {"e": body.employee_id, "t": appt_time}).scalar()
    if busy:
        raise HTTPException(409, f"该时段刚被其他患者约满（{busy}），请换一个时段")
    # 3) 同患者同时段重复
    dup = db.execute(text("""
        SELECT appt_id FROM t_appointment
        WHERE patient_id=:p AND appt_time=:t AND cancel_flag=0
    """), {"p": pid, "t": appt_time}).scalar()
    if dup:
        raise HTTPException(409, f"您此时段已有预约（{dup}）")
    aid = _next_id(db, "t_appointment", "appt_id", "A", 5)
    db.execute(text("""
        INSERT INTO t_appointment (appt_id, patient_id, employee_id, clinic_id, schedule_id,
                                   appt_time, visited, no_show, cancel_flag)
        VALUES (:aid, :pid, :eid, :cid, :sid, :t, 0, 0, 0)
    """), {"aid": aid, "pid": pid, "eid": body.employee_id,
           "cid": sch["clinic_id"], "sid": sch["schedule_id"], "t": appt_time})
    db.commit()
    return {"appt_id": aid, "msg": "预约成功"}


@router.get("/appointments", summary="我的预约列表")
def my_appointments(user: dict = Depends(get_current_patient), db: Session = Depends(get_db)):
    return db.execute(text(f"""
        SELECT a.appt_id, a.appt_time, a.clinic_id, e.name AS doctor_name,
               {STATUS_SQL} AS status, a.cancel_reason,
               a.visited, a.no_show, a.cancel_flag
        FROM t_appointment a
        JOIN t_employee e ON e.employee_id = a.employee_id
        WHERE a.patient_id = :p
        ORDER BY a.appt_time DESC LIMIT 50
    """), {"p": user["patient_id"]}).mappings().all()


@router.post("/appointments/{aid}/cancel", summary="取消我的预约（原因必填，UC3）")
def cancel(aid: str, body: dict, user: dict = Depends(get_current_patient),
           db: Session = Depends(get_db)):
    reason = (body.get("reason") or "").strip()
    if not reason:
        raise HTTPException(400, "取消原因必填（UC3 业务规则 2）")
    row = db.execute(text(f"""
        SELECT a.appt_id, a.patient_id, {STATUS_SQL} AS status
        FROM t_appointment a WHERE a.appt_id=:a
    """), {"a": aid}).mappings().first()
    if not row or row["patient_id"] != user["patient_id"]:
        raise HTTPException(404, "预约不存在")
    if row["status"] != "pending":
        raise HTTPException(400, "该预约已到诊 / 爽约或已取消，不能再变更")
    db.execute(text("""
        UPDATE t_appointment SET cancel_flag=1, cancel_time=NOW(), cancel_reason=:r
        WHERE appt_id=:a
    """), {"a": aid, "r": reason})
    db.commit()
    return {"msg": "已取消"}


@router.get("/visits", summary="我的就诊记录与结算单（UC4 / UC5 患者视角）")
def my_visits(user: dict = Depends(get_current_patient), db: Session = Depends(get_db)):
    return db.execute(text("""
        SELECT v.visit_id, v.visit_date, v.problem_note, e.name AS doctor_name,
               (SELECT ROUND(SUM(d.std_unit_qty*d.std_unit_price),2)
                  FROM t_treatment_detail d WHERE d.visit_id=v.visit_id) AS total_amount,
               (SELECT i.invoice_id FROM t_invoice i WHERE i.visit_id=v.visit_id) AS invoice_id,
               (SELECT i.total_price FROM t_invoice i WHERE i.visit_id=v.visit_id) AS invoice_total
        FROM t_visit_record v
        JOIN t_employee e ON e.employee_id = v.employee_id
        WHERE v.patient_id = :p
        ORDER BY v.visit_date DESC, v.visit_id DESC LIMIT 50
    """), {"p": user["patient_id"]}).mappings().all()
