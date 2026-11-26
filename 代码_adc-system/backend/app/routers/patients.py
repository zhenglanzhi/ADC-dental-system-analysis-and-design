# -*- coding: utf-8 -*-
"""UC2 患者建档与过敏史维护。"""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import get_current

router = APIRouter(prefix="/api/patients", tags=["03 患者管理"])


class PatientIn(BaseModel):
    name: str = Field(..., max_length=50)
    birth_date: Optional[date] = None
    bill_address: Optional[str] = Field(None, max_length=200)
    phone: str = Field(..., max_length=20, description="手机号，同时作为登录账号之一")
    email: Optional[str] = Field(None, max_length=100)
    emerg_contact_name: Optional[str] = Field(None, max_length=50)
    emerg_contact_phone: Optional[str] = Field(None, max_length=20)


def _next_id(db: Session, table: str, col: str, prefix: str, width: int) -> str:
    cur = db.execute(text(f"SELECT MAX({col}) FROM {table}")).scalar()
    n = int(cur[len(prefix):]) + 1 if cur else 1
    return f"{prefix}{n:0{width}d}"


def _detail(db: Session, pid: str) -> dict:
    row = db.execute(text("SELECT * FROM t_patient WHERE patient_id=:p"), {"p": pid}).mappings().first()
    if not row:
        raise HTTPException(404, "患者不存在")
    allergies = db.execute(text("""
        SELECT a.allergy_id, a.allergy_name, pa.record_time
        FROM t_patient_allergy pa JOIN t_allergy a ON a.allergy_id = pa.allergy_id
        WHERE pa.patient_id = :p ORDER BY a.allergy_id
    """), {"p": pid}).mappings().all()
    appts = db.execute(text("""
        SELECT ap.appt_id, ap.appt_time, ap.visited, ap.no_show, ap.cancel_flag,
               e.name AS doctor_name, ap.clinic_id
        FROM t_appointment ap JOIN t_employee e ON e.employee_id = ap.employee_id
        WHERE ap.patient_id = :p ORDER BY ap.appt_time DESC LIMIT 10
    """), {"p": pid}).mappings().all()
    return {"patient": row, "allergies": allergies, "recent_appointments": appts}


@router.get("", summary="患者分页查询")
def list_patients(keyword: str = Query("", description="姓名 / 手机号 / 患者编号"),
                  page: int = 1, size: int = 20,
                  db: Session = Depends(get_db), _=Depends(get_current)):
    like = f"%{keyword.strip()}%"
    where = "WHERE p.name LIKE :k OR p.phone LIKE :k OR p.patient_id LIKE :k" if keyword.strip() else ""
    total = db.execute(text(f"SELECT COUNT(*) FROM t_patient p {where}"), {"k": like}).scalar()
    rows = db.execute(text(f"""
        SELECT p.*, (SELECT COUNT(*) FROM t_patient_allergy pa WHERE pa.patient_id=p.patient_id) AS allergy_cnt
        FROM t_patient p {where}
        ORDER BY p.patient_id LIMIT :off, :lim
    """), {"k": like, "off": (page - 1) * size, "lim": size}).mappings().all()
    return {"total": total, "page": page, "size": size, "items": rows}


@router.post("", summary="新建患者档案（UC2）")
def create_patient(body: PatientIn, db: Session = Depends(get_db), _=Depends(get_current)):
    dup = db.execute(text("SELECT patient_id FROM t_patient WHERE phone=:ph"), {"ph": body.phone}).scalar()
    if dup:
        raise HTTPException(400, f"手机号已建档（{dup}），请直接检索该患者")
    pid = _next_id(db, "t_patient", "patient_id", "P", 4)
    db.execute(text("""
        INSERT INTO t_patient (patient_id, name, birth_date, bill_address, phone, email,
                               emerg_contact_name, emerg_contact_phone)
        VALUES (:pid, :name, :bd, :addr, :phone, :email, :en, :ep)
    """), {"pid": pid, "name": body.name, "bd": body.birth_date, "addr": body.bill_address,
           "phone": body.phone, "email": body.email,
           "en": body.emerg_contact_name, "ep": body.emerg_contact_phone})
    db.commit()
    return {"patient_id": pid, "msg": "建档成功"}


@router.get("/{pid}", summary="患者详情（含过敏史与最近预约）")
def get_patient(pid: str, db: Session = Depends(get_db), _=Depends(get_current)):
    return _detail(db, pid)


@router.put("/{pid}", summary="修改患者信息")
def update_patient(pid: str, body: PatientIn, db: Session = Depends(get_db), _=Depends(get_current)):
    if not db.execute(text("SELECT 1 FROM t_patient WHERE patient_id=:p"), {"p": pid}).scalar():
        raise HTTPException(404, "患者不存在")
    db.execute(text("""
        UPDATE t_patient SET name=:name, birth_date=:bd, bill_address=:addr, phone=:phone,
               email=:email, emerg_contact_name=:en, emerg_contact_phone=:ep
        WHERE patient_id=:pid
    """), {"pid": pid, "name": body.name, "bd": body.birth_date, "addr": body.bill_address,
           "phone": body.phone, "email": body.email,
           "en": body.emerg_contact_name, "ep": body.emerg_contact_phone})
    db.commit()
    return {"msg": "已保存"}


class AllergyIn(BaseModel):
    allergy_ids: list[str] = Field(default_factory=list, description="覆盖式设置，传空数组即清空")


@router.put("/{pid}/allergies", summary="设置过敏史（覆盖式）")
def set_allergies(pid: str, body: AllergyIn, db: Session = Depends(get_db), _=Depends(get_current)):
    if not db.execute(text("SELECT 1 FROM t_patient WHERE patient_id=:p"), {"p": pid}).scalar():
        raise HTTPException(404, "患者不存在")
    db.execute(text("DELETE FROM t_patient_allergy WHERE patient_id=:p"), {"p": pid})
    for aid in body.allergy_ids:
        db.execute(text("""
            INSERT INTO t_patient_allergy (patient_id, allergy_id, record_time)
            VALUES (:p, :a, NOW())
        """), {"p": pid, "a": aid})
    db.commit()
    return {"msg": "过敏史已更新", "count": len(body.allergy_ids)}
