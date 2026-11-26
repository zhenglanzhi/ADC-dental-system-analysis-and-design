# -*- coding: utf-8 -*-
"""UC12 权限管理：登录、当前用户、菜单下发。

演示账号统一口令见 core/security.py 的 DEFAULT_PASSWORD（adc123456）。
真实部署时应把 password_hash 落到 t_employee 扩展列或用独立账号表。
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import create_token, get_current, verify_password

router = APIRouter(prefix="/api/auth", tags=["01 认证与权限"])


class LoginIn(BaseModel):
    employee_id: str = Field(..., description="员工编号（E001…E019）或注册手机号")
    password: str = Field("", description="演示口令 adc123456")


def _role_ids(db: Session, eid: str) -> list[str]:
    return list(db.execute(
        text("SELECT role_id FROM t_employee_role WHERE employee_id=:eid"), {"eid": eid}
    ).scalars().all())


def _menus(db: Session, eid: str) -> list[str]:
    """UC12：员工 → 角色 → 菜单，解析出可用菜单权限码。"""
    return list(db.execute(text("""
        SELECT DISTINCT m.perm_code
        FROM t_employee_role er
        JOIN t_role_menu rm ON rm.role_id = er.role_id AND rm.enabled = '1'
        JOIN t_menu m ON m.menu_id = rm.menu_id
        WHERE er.employee_id = :eid
        ORDER BY m.perm_code
    """), {"eid": eid}).scalars().all())


@router.post("/login", summary="登录（UC12 角色 → 菜单）")
def login(body: LoginIn, db: Session = Depends(get_db)):
    row = db.execute(
        text("SELECT * FROM t_employee WHERE employee_id=:k OR phone=:k"),
        {"k": body.employee_id.strip()},
    ).mappings().first()
    if not row:
        raise HTTPException(status_code=401, detail="员工编号或手机号不存在")
    if not verify_password(body.password, row.get("password_hash")):
        raise HTTPException(status_code=401, detail="密码错误")

    eid = row["employee_id"]
    roles = _role_ids(db, eid)
    role_names = list(db.execute(
        text("SELECT role_name FROM t_role WHERE role_id IN :ids"), {"ids": tuple(roles) or ("",)}
    ).scalars().all()) if roles else []
    return {
        "token": create_token(eid, roles),
        "user": {"employee_id": eid, "name": row["name"], "position": row["position"],
                 "phone": row["phone"]},
        "roles": roles,
        "role_names": role_names,
        "menus": _menus(db, eid),
    }


@router.get("/me", summary="当前登录用户与菜单")
def me(user: dict = Depends(get_current)):
    return user
