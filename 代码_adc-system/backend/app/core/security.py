# -*- coding: utf-8 -*-
"""认证与权限：PBKDF2 密码哈希 + JWT + 菜单权限校验。"""
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db

bearer = HTTPBearer(auto_error=False)
DEFAULT_PASSWORD = "adc123456"   # 未设置密码的演示账号默认口令


def hash_password(pwd: str, salt: Optional[str] = None) -> str:
    salt = salt or os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", pwd.encode(), salt.encode(), 120_000)
    return f"pbkdf2${salt}${dk.hex()}"


def verify_password(pwd: str, stored: Optional[str]) -> bool:
    if not stored:
        return pwd == DEFAULT_PASSWORD
    try:
        _, salt, digest = stored.split("$")
    except ValueError:
        return False
    calc = hashlib.pbkdf2_hmac("sha256", pwd.encode(), salt.encode(), 120_000).hex()
    return hmac.compare_digest(calc, digest)


def create_token(employee_id: str, role_codes: list[str]) -> str:
    payload = {
        "sub": employee_id,
        "roles": role_codes,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_patient_token(patient_id: str) -> str:
    """患者端（小程序）登录态：scope=patient，与员工 token 隔离。"""
    payload = {
        "sub": patient_id,
        "scope": "patient",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def get_current_patient(db: Session = Depends(get_db),
                        cred: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> dict:
    """患者端鉴权：仅接受 scope=patient 的 token。"""
    if cred is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未登录")
    payload = decode_token(cred.credentials)
    if payload.get("scope") != "patient":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="请使用患者账号登录")
    pid = payload.get("sub")
    row = db.execute(text(
        "SELECT patient_id, name, phone, birth_date FROM t_patient WHERE patient_id=:pid"
    ), {"pid": pid}).mappings().first()
    if not row:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="患者档案不存在")
    return dict(row)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="登录状态已失效，请重新登录")


def get_current(db: Session = Depends(get_db),
                cred: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> dict:
    if cred is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未登录")
    payload = decode_token(cred.credentials)
    eid = payload.get("sub")
    row = db.execute(text(
        "SELECT e.employee_id, e.name, e.position FROM t_employee e WHERE e.employee_id=:eid"
    ), {"eid": eid}).mappings().first()
    if not row:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="账号不存在")
    menus = db.execute(text("""
        SELECT DISTINCT m.perm_code
        FROM t_employee_role er
        JOIN t_role_menu rm ON rm.role_id = er.role_id AND rm.enabled = '1'
        JOIN t_menu m ON m.menu_id = rm.menu_id
        WHERE er.employee_id = :eid
    """), {"eid": eid}).scalars().all()
    return {"employee_id": row["employee_id"], "name": row["name"],
            "position": row["position"], "menus": list(menus),
            "roles": payload.get("roles", [])}


def require_menu(code: str):
    """菜单级权限依赖：对应 UC12 角色→菜单 解析。"""
    def _checker(user: dict = Depends(get_current)) -> dict:
        if "all" in user["menus"] or code in user["menus"]:
            return user
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail=f"当前角色无「{code}」菜单权限（UC12）")
    return _checker
