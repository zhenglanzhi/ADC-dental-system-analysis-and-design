# -*- coding: utf-8 -*-
"""基础字典：诊所、过敏症、资质、治疗项目目录、角色、菜单、成本类型。

前端所有下拉框的数据来源；对应 UC11 诊所主数据维护、UC13 治疗项目目录维护、UC12 角色菜单。
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import get_current

router = APIRouter(prefix="/api/dicts", tags=["02 基础字典"])

COST_TYPES = [
    {"code": "1", "name": "耗材成本"},
    {"code": "2", "name": "运营成本"},
]


@router.get("/clinics", summary="诊所列表（15 家门店）")
def clinics(db: Session = Depends(get_db), _=Depends(get_current)):
    return db.execute(text("""
        SELECT clinic_id, post_address, manager_name, phone, email, office_area, status
        FROM t_clinic ORDER BY clinic_id
    """)).mappings().all()


@router.get("/allergies", summary="过敏症字典")
def allergies(db: Session = Depends(get_db), _=Depends(get_current)):
    return db.execute(text("SELECT allergy_id, allergy_name FROM t_allergy ORDER BY allergy_id")).mappings().all()


@router.get("/qualifications", summary="牙医资质字典")
def qualifications(db: Session = Depends(get_db), _=Depends(get_current)):
    return db.execute(text("SELECT qual_id, qual_name, issue_info FROM t_qualification ORDER BY qual_id")).mappings().all()


@router.get("/treatments", summary="治疗项目目录（UC13）")
def treatments(db: Session = Depends(get_db), _=Depends(get_current)):
    return db.execute(text("""
        SELECT treat_id, treat_code, treat_name, std_unit_price, category, status
        FROM t_treatment_catalog ORDER BY category, treat_id
    """)).mappings().all()


@router.get("/roles", summary="角色列表（5 个内置角色）")
def roles(db: Session = Depends(get_db), _=Depends(get_current)):
    return db.execute(text("SELECT role_id, role_name, status FROM t_role ORDER BY role_id")).mappings().all()


@router.get("/menus", summary="菜单与权限码")
def menus(db: Session = Depends(get_db), _=Depends(get_current)):
    return db.execute(text("""
        SELECT menu_id, menu_name, menu_type, perm_code FROM t_menu ORDER BY menu_id
    """)).mappings().all()


@router.get("/cost-types", summary="成本类型")
def cost_types(_=Depends(get_current)):
    return COST_TYPES


def _next_id(db: Session, table: str, col: str, prefix: str, width: int) -> str:
    row = db.execute(text(f"SELECT MAX({col}) AS m FROM {table} WHERE {col} LIKE :p"),
                     {"p": prefix + "%"}).mappings().first()
    n = int(row["m"][len(prefix):]) + 1 if row and row["m"] else 1
    return f"{prefix}{n:0{width}d}"


def _log(db: Session, eid: str, action: str):
    db.execute(text("""INSERT INTO t_operation_log (log_id, employee_id, action, op_time)
        VALUES (:lid, :eid, :act, NOW())"""),
        {"lid": _next_id(db, "t_operation_log", "log_id", "LG", 4), "eid": eid, "act": action})


class ClinicBody(BaseModel):
    clinic_id: str
    post_address: str
    manager_name: str
    phone: str
    email: str | None = None
    office_area: float


class ClinicStatusBody(BaseModel):
    status: str  # '1' 启用 / '0' 停用


class TreatmentBody(BaseModel):
    treat_code: str
    treat_name: str
    std_unit_price: float
    category: str


class TreatmentStatusBody(BaseModel):
    status: str  # '1' 启用 / '0' 停用


# ---------------- UC11 诊所主数据维护 ----------------

@router.post("/clinics", summary="新增诊所（UC11）")
def add_clinic(body: ClinicBody, db: Session = Depends(get_db), user=Depends(get_current)):
    if not body.post_address.strip() or not body.manager_name.strip() or not body.phone.strip():
        raise HTTPException(400, "必填项缺失：邮政地址 / 主管姓名 / 电话（UC11 扩展 4a）")
    if body.office_area <= 0:
        raise HTTPException(400, "办公面积必须为正数（UC11 扩展 4a）")
    if db.execute(text("SELECT 1 FROM t_clinic WHERE clinic_id=:c"), {"c": body.clinic_id}).first():
        raise HTTPException(400, f"诊所编号 {body.clinic_id} 已存在，每个诊所编号唯一（UC11 业务规则 1）")
    db.execute(text("""INSERT INTO t_clinic
        (clinic_id, post_address, manager_name, phone, email, office_area, status)
        VALUES (:c, :addr, :mgr, :ph, :em, :area, '1')"""),
        {"c": body.clinic_id, "addr": body.post_address.strip(), "mgr": body.manager_name.strip(),
         "ph": body.phone.strip(), "em": body.email, "area": body.office_area})
    _log(db, user["employee_id"], f"新增诊所 {body.clinic_id}")
    db.commit()
    return {"msg": "新增成功", "clinic_id": body.clinic_id}


@router.put("/clinics/{cid}", summary="修改诊所信息（UC11）")
def update_clinic(cid: str, body: ClinicBody, db: Session = Depends(get_db), user=Depends(get_current)):
    if not db.execute(text("SELECT 1 FROM t_clinic WHERE clinic_id=:c"), {"c": cid}).first():
        raise HTTPException(404, "诊所不存在")
    if not body.post_address.strip() or not body.manager_name.strip() or not body.phone.strip():
        raise HTTPException(400, "必填项缺失：邮政地址 / 主管姓名 / 电话（UC11 扩展 4a）")
    if body.office_area <= 0:
        raise HTTPException(400, "办公面积必须为正数（UC11 扩展 4a）")
    db.execute(text("""UPDATE t_clinic SET post_address=:addr, manager_name=:mgr,
        phone=:ph, email=:em, office_area=:area WHERE clinic_id=:c"""),
        {"c": cid, "addr": body.post_address.strip(), "mgr": body.manager_name.strip(),
         "ph": body.phone.strip(), "em": body.email, "area": body.office_area})
    _log(db, user["employee_id"], f"修改诊所 {cid} 信息")
    db.commit()
    return {"msg": "修改成功"}


@router.put("/clinics/{cid}/status", summary="诊所启用/停用（UC11：已产生就诊记录不可删除只可停用）")
def set_clinic_status(cid: str, body: ClinicStatusBody, db: Session = Depends(get_db), user=Depends(get_current)):
    if body.status not in ("0", "1"):
        raise HTTPException(400, "状态只能是 1 启用 / 0 停用")
    if not db.execute(text("SELECT 1 FROM t_clinic WHERE clinic_id=:c"), {"c": cid}).first():
        raise HTTPException(404, "诊所不存在")
    db.execute(text("UPDATE t_clinic SET status=:s WHERE clinic_id=:c"), {"s": body.status, "c": cid})
    _log(db, user["employee_id"], f"诊所 {cid} 状态变更为 {'启用' if body.status == '1' else '停用'}")
    db.commit()
    return {"msg": "状态已更新"}


# ---------------- UC13 治疗项目目录维护 ----------------

def _check_treatment_body(db: Session, body: TreatmentBody, exclude_tid: str | None = None):
    if not body.treat_code.strip() or not body.treat_name.strip() or not body.category.strip():
        raise HTTPException(400, "必填项缺失：编码 / 名称 / 分类（UC13 扩展 4a）")
    if body.std_unit_price is None or body.std_unit_price <= 0:
        raise HTTPException(400, "标准价必须为正数（UC13 扩展 4a）")
    q = db.execute(text("SELECT treat_id FROM t_treatment_catalog WHERE treat_code=:c"),
                   {"c": body.treat_code.strip()})
    dup = q.mappings().first()
    if dup and (exclude_tid is None or dup["treat_id"] != exclude_tid):
        raise HTTPException(400, f"治疗编码 {body.treat_code} 已存在，编码须唯一（UC13 扩展 3a）")


@router.post("/treatments", summary="新增治疗项目（UC13）")
def add_treatment(body: TreatmentBody, db: Session = Depends(get_db), user=Depends(get_current)):
    _check_treatment_body(db, body)
    tid = _next_id(db, "t_treatment_catalog", "treat_id", "T", 3)
    db.execute(text("""INSERT INTO t_treatment_catalog
        (treat_id, treat_code, treat_name, std_unit_price, category, status)
        VALUES (:tid, :code, :name, :price, :cat, '1')"""),
        {"tid": tid, "code": body.treat_code.strip(), "name": body.treat_name.strip(),
         "price": body.std_unit_price, "cat": body.category.strip()})
    _log(db, user["employee_id"], f"新增治疗项目 {body.treat_code} {body.treat_name}")
    db.commit()
    return {"msg": "新增成功", "treat_id": tid}


@router.put("/treatments/{tid}", summary="修改治疗项目（UC13：被引用项目可调价与状态，不可删除）")
def update_treatment(tid: str, body: TreatmentBody, db: Session = Depends(get_db), user=Depends(get_current)):
    if not db.execute(text("SELECT 1 FROM t_treatment_catalog WHERE treat_id=:t"), {"t": tid}).first():
        raise HTTPException(404, "治疗项目不存在")
    _check_treatment_body(db, body, exclude_tid=tid)
    db.execute(text("""UPDATE t_treatment_catalog SET treat_code=:code, treat_name=:name,
        std_unit_price=:price, category=:cat WHERE treat_id=:t"""),
        {"t": tid, "code": body.treat_code.strip(), "name": body.treat_name.strip(),
         "price": body.std_unit_price, "cat": body.category.strip()})
    _log(db, user["employee_id"], f"修改治疗项目 {body.treat_code}（UC13 变更留痕）")
    db.commit()
    return {"msg": "修改成功"}


@router.put("/treatments/{tid}/status", summary="治疗项目启用/停用（UC13：被引用只可停用不可删除）")
def set_treatment_status(tid: str, body: TreatmentStatusBody, db: Session = Depends(get_db), user=Depends(get_current)):
    if body.status not in ("0", "1"):
        raise HTTPException(400, "状态只能是 1 启用 / 0 停用")
    if not db.execute(text("SELECT 1 FROM t_treatment_catalog WHERE treat_id=:t"), {"t": tid}).first():
        raise HTTPException(404, "治疗项目不存在")
    db.execute(text("UPDATE t_treatment_catalog SET status=:s WHERE treat_id=:t"), {"s": body.status, "t": tid})
    _log(db, user["employee_id"], f"治疗项目 {tid} 状态变更为 {'启用' if body.status == '1' else '停用'}")
    db.commit()
    return {"msg": "状态已更新"}
