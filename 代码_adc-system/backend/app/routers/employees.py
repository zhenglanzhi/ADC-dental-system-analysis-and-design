# -*- coding: utf-8 -*-
"""员工与角色（UC12）、牙医资质维护。"""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import get_current, require_menu

router = APIRouter(prefix="/api/employees", tags=["08 员工与角色"])


def _next_id(db: Session, prefix: str, width: int) -> str:
    cur = db.execute(text("SELECT MAX(employee_id) FROM t_employee")).scalar()
    n = int(cur[len(prefix):]) + 1 if cur else 1
    while db.execute(text("SELECT 1 FROM t_employee WHERE employee_id=:e"),
                     {"e": f"{prefix}{n:0{width}d}"}).scalar():
        n += 1
    return f"{prefix}{n:0{width}d}"


@router.get("", summary="员工列表（含角色与资质）")
def list_employees(position: Optional[str] = None, keyword: str = "",
                   page: int = 1, size: int = 50,
                   db: Session = Depends(get_db), _=Depends(get_current)):
    conds, params = ["1=1"], {"off": (page - 1) * size, "lim": size}
    if position:
        conds.append("e.position = :pos"); params["pos"] = position
    if keyword.strip():
        conds.append("(e.name LIKE :kw OR e.employee_id LIKE :kw OR e.phone LIKE :kw)")
        params["kw"] = f"%{keyword.strip()}%"
    where = " AND ".join(conds)
    total = db.execute(text(f"SELECT COUNT(*) FROM t_employee e WHERE {where}"), params).scalar()
    rows = db.execute(text(f"""
        SELECT e.*,
          (SELECT GROUP_CONCAT(r.role_name) FROM t_employee_role er
             JOIN t_role r ON r.role_id=er.role_id WHERE er.employee_id=e.employee_id) AS role_names,
          (SELECT GROUP_CONCAT(CONCAT(q.qual_name,'(',q.issue_info,')'))
             FROM t_dentist_qualification dq JOIN t_qualification q ON q.qual_id=dq.qual_id
            WHERE dq.employee_id=e.employee_id) AS qualifications,
          (SELECT COUNT(*) FROM t_schedule s WHERE s.employee_id=e.employee_id) AS schedule_cnt
        FROM t_employee e WHERE {where}
        ORDER BY e.employee_id LIMIT :off, :lim
    """), params).mappings().all()
    return {"total": total, "page": page, "size": size, "items": rows}


@router.get("/dentists", summary="牙医下拉（含所属诊所与资质）")
def dentists(db: Session = Depends(get_db), _=Depends(get_current)):
    return db.execute(text("""
        SELECT e.employee_id, e.name, e.position,
               (SELECT GROUP_CONCAT(DISTINCT s.clinic_id) FROM t_schedule s
                 WHERE s.employee_id=e.employee_id) AS clinic_ids,
               (SELECT GROUP_CONCAT(q.qual_name) FROM t_dentist_qualification dq
                 JOIN t_qualification q ON q.qual_id=dq.qual_id
                WHERE dq.employee_id=e.employee_id) AS qualifications
        FROM t_employee e WHERE e.position='牙医' ORDER BY e.employee_id
    """)).mappings().all()


@router.get("/{eid}", summary="员工详情")
def get_employee(eid: str, db: Session = Depends(get_db), _=Depends(get_current)):
    row = db.execute(text("SELECT * FROM t_employee WHERE employee_id=:e"),
                     {"e": eid}).mappings().first()
    if not row:
        raise HTTPException(404, "员工不存在")
    roles = db.execute(text("""
        SELECT r.role_id, r.role_name FROM t_employee_role er
        JOIN t_role r ON r.role_id=er.role_id WHERE er.employee_id=:e
    """), {"e": eid}).mappings().all()
    quals = db.execute(text("""
        SELECT q.qual_id, q.qual_name, q.issue_info, dq.record_date
        FROM t_dentist_qualification dq JOIN t_qualification q ON q.qual_id=dq.qual_id
        WHERE dq.employee_id=:e
    """), {"e": eid}).mappings().all()
    return {"employee": row, "roles": roles, "qualifications": quals}


class EmployeeIn(BaseModel):
    name: str = Field(..., max_length=50)
    position: str = Field(..., description="CEO / 系统管理员 / 财务 / 前台客服 / 牙医")
    phone: str = Field(..., max_length=20)
    birth_date: Optional[date] = None
    home_address: Optional[str] = Field(None, max_length=200)
    email: Optional[str] = Field(None, max_length=100)
    role_ids: list[str] = Field(default_factory=list)
    qual_ids: list[str] = Field(default_factory=list, description="牙医资质")


@router.post("", summary="新增员工（UC12 分配角色）")
def create_employee(body: EmployeeIn, db: Session = Depends(get_db),
                    _=Depends(require_menu("employee"))):
    if db.execute(text("SELECT 1 FROM t_employee WHERE phone=:p"), {"p": body.phone}).scalar():
        raise HTTPException(400, "该手机号已被其他员工占用")
    eid = _next_id(db, "E", 3)
    db.execute(text("""
        INSERT INTO t_employee (employee_id, name, birth_date, home_address, phone, email, position)
        VALUES (:e, :n, :bd, :addr, :ph, :em, :pos)
    """), {"e": eid, "n": body.name, "bd": body.birth_date, "addr": body.home_address,
           "ph": body.phone, "em": body.email, "pos": body.position})
    for rid in body.role_ids:
        db.execute(text("INSERT INTO t_employee_role (employee_id, role_id) VALUES (:e, :r)"),
                   {"e": eid, "r": rid})
    for qid in body.qual_ids:
        db.execute(text("""
            INSERT INTO t_dentist_qualification (employee_id, qual_id, record_date)
            VALUES (:e, :q, CURDATE())
        """), {"e": eid, "q": qid})
    db.commit()
    return {"employee_id": eid, "msg": "员工已新增"}


class EmployeePut(BaseModel):
    name: str
    position: str
    phone: str
    birth_date: Optional[date] = None
    home_address: Optional[str] = None
    email: Optional[str] = None


@router.put("/{eid}", summary="修改员工信息")
def update_employee(eid: str, body: EmployeePut, db: Session = Depends(get_db),
                    _=Depends(require_menu("employee"))):
    if not db.execute(text("SELECT 1 FROM t_employee WHERE employee_id=:e"), {"e": eid}).scalar():
        raise HTTPException(404, "员工不存在")
    db.execute(text("""
        UPDATE t_employee SET name=:n, position=:pos, phone=:ph, birth_date=:bd,
               home_address=:addr, email=:em WHERE employee_id=:e
    """), {"n": body.name, "pos": body.position, "ph": body.phone, "bd": body.birth_date,
           "addr": body.home_address, "em": body.email, "e": eid})
    db.commit()
    return {"msg": "已保存"}


class RolesIn(BaseModel):
    role_ids: list[str] = Field(default_factory=list)


@router.put("/{eid}/roles", summary="设置员工角色（覆盖式，UC12）")
def set_roles(eid: str, body: RolesIn, db: Session = Depends(get_db),
              _=Depends(require_menu("role"))):
    if not db.execute(text("SELECT 1 FROM t_employee WHERE employee_id=:e"), {"e": eid}).scalar():
        raise HTTPException(404, "员工不存在")
    db.execute(text("DELETE FROM t_employee_role WHERE employee_id=:e"), {"e": eid})
    for rid in body.role_ids:
        db.execute(text("INSERT INTO t_employee_role (employee_id, role_id) VALUES (:e, :r)"),
                   {"e": eid, "r": rid})
    db.commit()
    return {"msg": "角色已更新，重新登录后菜单生效", "count": len(body.role_ids)}


@router.put("/{eid}/qualifications", summary="设置牙医资质")
def set_quals(eid: str, body: RolesIn, db: Session = Depends(get_db),
              _=Depends(require_menu("employee"))):
    db.execute(text("DELETE FROM t_dentist_qualification WHERE employee_id=:e"), {"e": eid})
    for qid in body.role_ids:
        db.execute(text("""
            INSERT INTO t_dentist_qualification (employee_id, qual_id, record_date)
            VALUES (:e, :q, CURDATE())
        """), {"e": eid, "q": qid})
    db.commit()
    return {"msg": "资质已更新"}
