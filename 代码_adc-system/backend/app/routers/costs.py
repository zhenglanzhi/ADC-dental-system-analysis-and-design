# -*- coding: utf-8 -*-
"""UC14 成本费用录入 / UC10 绩效奖金发放。

成本类型：1 耗材成本，2 运营成本；employee_id 为空表示诊所公共费用，
报表侧按各牙医收入占比分摊（UC9 规则 5）。
"""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import get_current, require_menu

router = APIRouter(prefix="/api", tags=["07 成本与激励"])


def _next_id(db: Session, table: str, col: str, prefix: str, width: int) -> str:
    cur = db.execute(text(f"SELECT MAX({col}) FROM {table}")).scalar()
    n = int(cur[len(prefix):]) + 1 if cur else 1
    return f"{prefix}{n:0{width}d}"


@router.get("/costs", summary="成本记录列表（UC14）")
def list_costs(period: Optional[str] = None, clinic_id: Optional[str] = None,
               cost_type: Optional[str] = None, page: int = 1, size: int = 50,
               db: Session = Depends(get_db), _=Depends(get_current)):
    conds, params = ["1=1"], {"off": (page - 1) * size, "lim": size}
    if period:
        conds.append("c.period = :p"); params["p"] = period
    if clinic_id:
        conds.append("c.clinic_id = :cid"); params["cid"] = clinic_id
    if cost_type:
        conds.append("c.cost_type = :ct"); params["ct"] = cost_type
    where = " AND ".join(conds)
    total = db.execute(text(f"SELECT COUNT(*) FROM t_cost_record c WHERE {where}"), params).scalar()
    rows = db.execute(text(f"""
        SELECT c.*, e.name AS employee_name, cl.post_address,
               CASE c.cost_type WHEN '1' THEN '耗材成本' ELSE '运营成本' END AS type_name,
               CASE WHEN c.employee_id IS NULL THEN '诊所公共' ELSE '个人归属' END AS scope
        FROM t_cost_record c
        LEFT JOIN t_employee e ON e.employee_id = c.employee_id
        LEFT JOIN t_clinic cl ON cl.clinic_id = c.clinic_id
        WHERE {where}
        ORDER BY c.period DESC, c.cost_id LIMIT :off, :lim
    """), params).mappings().all()
    return {"total": total, "page": page, "size": size, "items": rows}


class CostIn(BaseModel):
    employee_id: Optional[str] = Field(None, description="留空 = 诊所公共费用")
    clinic_id: str
    cost_type: str = Field(..., description="1 耗材 / 2 运营")
    period: str = Field(..., description="如 2026Q3")
    amount: float = Field(..., gt=0)
    record_date: Optional[date] = None


@router.post("/costs", summary="录入一笔成本（UC14）")
def create_cost(body: CostIn, db: Session = Depends(get_db),
                user: dict = Depends(require_menu("cost"))):
    if body.cost_type not in ("1", "2"):
        raise HTTPException(400, "成本类型只能是 1 耗材 / 2 运营")
    if len(body.period) != 6 or "Q" not in body.period:
        raise HTTPException(400, "期间格式应为 2026Q3")
    if not db.execute(text("SELECT 1 FROM t_clinic WHERE clinic_id=:c"),
                      {"c": body.clinic_id}).scalar():
        raise HTTPException(400, "诊所不存在")
    if body.employee_id and not db.execute(
            text("SELECT 1 FROM t_employee WHERE employee_id=:e"), {"e": body.employee_id}).scalar():
        raise HTTPException(400, "员工不存在")

    cid = _next_id(db, "t_cost_record", "cost_id", "CS", 4)
    db.execute(text("""
        INSERT INTO t_cost_record
            (cost_id, employee_id, clinic_id, cost_type, period, amount, record_date, operator_id)
        VALUES (:c, :e, :cl, :ct, :p, :a, :d, :op)
    """), {"c": cid, "e": body.employee_id, "cl": body.clinic_id, "ct": body.cost_type,
           "p": body.period, "a": body.amount,
           "d": body.record_date or date.today(), "op": user["employee_id"]})
    db.commit()
    return {"cost_id": cid, "msg": "成本已录入"}


@router.delete("/costs/{cid}", summary="删除成本记录（未生成业绩前）")
def delete_cost(cid: str, db: Session = Depends(get_db), _=Depends(require_menu("cost"))):
    row = db.execute(text("SELECT period FROM t_cost_record WHERE cost_id=:c"),
                     {"c": cid}).mappings().first()
    if not row:
        raise HTTPException(404, "成本记录不存在")
    db.execute(text("DELETE FROM t_cost_record WHERE cost_id=:c"), {"c": cid})
    db.commit()
    return {"msg": f"已删除，建议重算 {row['period']} 业绩"}


@router.get("/incentives", summary="激励发放记录（UC10）")
def list_incentives(db: Session = Depends(get_db), _=Depends(get_current)):
    return db.execute(text("""
        SELECT i.*, p.quarter, p.bonus_fund, p.employee_id, e.name AS employee_name
        FROM t_incentive i
        JOIN t_quarter_performance p ON p.perf_id = i.perf_id
        JOIN t_employee e ON e.employee_id = p.employee_id
        ORDER BY i.pay_date DESC, i.incentive_id DESC
    """)).mappings().all()


class IncentiveIn(BaseModel):
    perf_id: str
    amount: float = Field(..., gt=0, description="本次发放金额，不得超过该期应发余额")
    pay_date: Optional[date] = None


@router.post("/incentives", summary="登记激励发放（UC10，分期累计不超应发）")
def create_incentive(body: IncentiveIn, db: Session = Depends(get_db),
                     user: dict = Depends(require_menu("cost"))):
    perf = db.execute(text("""
        SELECT perf_id, employee_id, bonus_fund FROM t_quarter_performance WHERE perf_id=:p
    """), {"p": body.perf_id}).mappings().first()
    if not perf:
        raise HTTPException(404, "业绩记录不存在")
    paid = float(db.execute(text("""
        SELECT COALESCE(SUM(amount), 0) FROM t_incentive WHERE perf_id=:p
    """), {"p": body.perf_id}).scalar() or 0)
    fund = float(perf["bonus_fund"])
    if paid + body.amount > fund + 1e-6:
        raise HTTPException(400, f"累计发放 {paid + body.amount:.2f} 超过应发激励 {fund:.2f}（UC10 扩展 2a）")

    iid = _next_id(db, "t_incentive", "incentive_id", "INC", 3)
    db.execute(text("""
        INSERT INTO t_incentive (incentive_id, perf_id, amount, pay_date, status, operator_id)
        VALUES (:i, :p, :a, :d, '1', :op)
    """), {"i": iid, "p": body.perf_id, "a": body.amount,
           "d": body.pay_date or date.today(), "op": user["employee_id"]})
    db.commit()
    return {"incentive_id": iid, "paid_total": round(paid + body.amount, 2),
            "remain": round(fund - paid - body.amount, 2)}
