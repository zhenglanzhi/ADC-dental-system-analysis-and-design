# -*- coding: utf-8 -*-
"""UC9 季度业绩报表 + 愿景度量（取消率）+ 工作台 KPI。

取消率口径（与愿景图、UC3 业务规则 2 一致）：
取消率 =（爽约数 + 取消数）÷ 预约总数 × 100%
"""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import get_current, require_menu

router = APIRouter(prefix="/api/reports", tags=["06 报表与 KPI"])

BONUS_RATE = 0.10  # 奖金池比例：净利 × 10%（UC10 口径）


def _quarter_range(quarter: str) -> tuple[date, date]:
    try:
        year, q = int(quarter[:4]), int(quarter[-1])
    except Exception:
        raise HTTPException(400, "季度格式应为 2026Q3")
    if q not in (1, 2, 3, 4):
        raise HTTPException(400, "季度应为 Q1–Q4")
    start_month = (q - 1) * 3 + 1
    d1 = date(year, start_month, 1)
    d2 = date(year + (1 if start_month == 10 else 0),
              (start_month + 3) % 12 + (0 if start_month == 10 else 0), 1)
    from datetime import timedelta
    return d1, d2 - timedelta(days=1)


@router.get("/cancellation-rate", summary="取消率报表（愿景度量口径）")
def cancellation_rate(quarter: str = Query("2026Q3", description="如 2026Q3；不传则统计全部"),
                      clinic_id: Optional[str] = None,
                      db: Session = Depends(get_db), _=Depends(get_current)):
    conds, params = ["1=1"], {}
    if quarter:
        d1, d2 = _quarter_range(quarter)
        conds.append("DATE(a.appt_time) BETWEEN :d1 AND :d2")
        params.update({"d1": d1, "d2": d2})
    if clinic_id:
        conds.append("a.clinic_id = :cid"); params["cid"] = clinic_id
    where = " AND ".join(conds)

    overall = db.execute(text(f"""
        SELECT COUNT(*) AS total, SUM(a.visited) AS visited, SUM(a.no_show) AS no_show,
               SUM(a.cancel_flag) AS cancel,
               ROUND((SUM(a.no_show) + SUM(a.cancel_flag)) / COUNT(*) * 100, 2) AS rate
        FROM t_appointment a WHERE {where}
    """), params).mappings().first()

    by_clinic = db.execute(text(f"""
        SELECT a.clinic_id, c.post_address,
               COUNT(*) AS total, SUM(a.no_show) AS no_show, SUM(a.cancel_flag) AS cancel,
               ROUND((SUM(a.no_show) + SUM(a.cancel_flag)) / COUNT(*) * 100, 2) AS rate
        FROM t_appointment a JOIN t_clinic c ON c.clinic_id = a.clinic_id
        WHERE {where} GROUP BY a.clinic_id, c.post_address ORDER BY rate DESC
    """), params).mappings().all()

    by_month = db.execute(text(f"""
        SELECT DATE_FORMAT(a.appt_time, '%Y-%m') AS month,
               COUNT(*) AS total, SUM(a.no_show) AS no_show, SUM(a.cancel_flag) AS cancel,
               ROUND((SUM(a.no_show) + SUM(a.cancel_flag)) / COUNT(*) * 100, 2) AS rate
        FROM t_appointment a WHERE {where}
        GROUP BY month ORDER BY month
    """), params).mappings().all()

    return {"quarter": quarter, "formula": "（爽约数 + 取消数）÷ 预约总数 × 100%",
            "overall": overall, "by_clinic": by_clinic, "by_month": by_month}


@router.get("/performance", summary="季度业绩列表（UC9）")
def performance(quarter: str = "2026Q3", db: Session = Depends(get_db), _=Depends(get_current)):
    rows = db.execute(text("""
        SELECT p.perf_id, p.employee_id, e.name AS doctor_name, p.quarter,
               p.income, p.supply_cost, p.opex_cost, p.net_profit, p.bonus_fund, p.approve_status
        FROM t_quarter_performance p JOIN t_employee e ON e.employee_id = p.employee_id
        WHERE p.quarter = :q ORDER BY p.net_profit DESC
    """), {"q": quarter}).mappings().all()
    return {"quarter": quarter,
            "total_income": round(sum(float(r["income"]) for r in rows), 2),
            "total_profit": round(sum(float(r["net_profit"]) for r in rows), 2),
            "items": rows}


@router.post("/performance/generate", summary="按发票与成本重算季度业绩（含公共成本分摊）")
def generate_performance(quarter: str = Query("2026Q3"),
                         db: Session = Depends(get_db),
                         _=Depends(require_menu("report"))):
    d1, d2 = _quarter_range(quarter)

    # 1) 收入：按牙医汇总该季度结算单
    income = {r["employee_id"]: float(r["income"]) for r in db.execute(text("""
        SELECT v.employee_id, SUM(i.total_price) AS income
        FROM t_invoice i JOIN t_visit_record v ON v.visit_id = i.visit_id
        WHERE DATE(i.invoice_time) BETWEEN :d1 AND :d2
        GROUP BY v.employee_id
    """), {"d1": d1, "d2": d2}).mappings().all()}

    # 2) 专属成本（耗材 1 / 运营 2，挂在具体牙医名下）
    own = {r["employee_id"]: {"1": float(r["c1"] or 0), "2": float(r["c2"] or 0)}
           for r in db.execute(text("""
        SELECT employee_id,
               SUM(CASE WHEN cost_type='1' THEN amount END) AS c1,
               SUM(CASE WHEN cost_type='2' THEN amount END) AS c2
        FROM t_cost_record
        WHERE period = :q AND employee_id IS NOT NULL
        GROUP BY employee_id
    """), {"q": quarter}).mappings().all()}

    # 3) 公共运营成本（employee_id 为空）→ 按各牙医收入占比分摊（UC9 业务规则 5）
    public = float(db.execute(text("""
        SELECT COALESCE(SUM(amount), 0) FROM t_cost_record
        WHERE period = :q AND cost_type = '2' AND employee_id IS NULL
    """), {"q": quarter}).scalar() or 0)
    total_income = sum(income.values()) or 1.0

    if not income:
        raise HTTPException(400, f"{quarter} 没有结算数据，无法生成业绩")

    written = []
    for eid, inc in income.items():
        share = round(public * inc / total_income, 2)
        sup = own.get(eid, {}).get("1", 0.0)
        opex = own.get(eid, {}).get("2", 0.0) + share
        net = round(inc - sup - opex, 2)
        bonus = round(net * BONUS_RATE, 2) if net > 0 else 0.0

        exist = db.execute(text("""
            SELECT perf_id FROM t_quarter_performance WHERE employee_id=:e AND quarter=:q
        """), {"e": eid, "q": quarter}).scalar()
        if exist:
            db.execute(text("""
                UPDATE t_quarter_performance
                SET income=:inc, supply_cost=:sup, opex_cost=:op, net_profit=:net, bonus_fund=:b
                WHERE perf_id=:p
            """), {"inc": inc, "sup": sup, "op": opex, "net": net, "b": bonus, "p": exist})
            pid = exist
        else:
            n = db.execute(text("SELECT COUNT(*) FROM t_quarter_performance")).scalar() + 1
            pid = f"PF{n:03d}"
            db.execute(text("""
                INSERT INTO t_quarter_performance
                    (perf_id, employee_id, quarter, income, supply_cost, opex_cost,
                     net_profit, bonus_fund, approve_status)
                VALUES (:p, :e, :q, :inc, :sup, :op, :net, :b, '0')
            """), {"p": pid, "e": eid, "q": quarter, "inc": inc, "sup": sup,
                   "op": opex, "net": net, "b": bonus})
        written.append({"employee_id": eid, "perf_id": pid, "income": inc,
                        "public_shared": share, "net_profit": net, "bonus_fund": bonus})
    db.commit()
    return {"quarter": quarter, "public_cost_total": public,
            "allocation_rule": "公共运营成本按各牙医当期收入占比分摊（UC9 规则 5）",
            "count": len(written), "items": written}


@router.get("/dashboard", summary="工作台 KPI")
def dashboard(db: Session = Depends(get_db), _=Depends(get_current)):
    today = date.today()
    kpi = db.execute(text("""
        SELECT
          (SELECT COUNT(*) FROM t_appointment WHERE DATE(appt_time)=:t) AS today_appts,
          (SELECT COUNT(*) FROM t_appointment WHERE DATE(appt_time)=:t AND visited=1) AS today_visited,
          (SELECT COUNT(*) FROM t_patient) AS patients,
          (SELECT COUNT(*) FROM t_clinic WHERE status='1') AS clinics,
          (SELECT COUNT(*) FROM t_employee WHERE position='牙医') AS dentists,
          (SELECT COALESCE(ROUND(SUM(total_price),2),0) FROM t_invoice WHERE DATE_FORMAT(invoice_time,'%Y-%m')=DATE_FORMAT(:t,'%Y-%m')) AS month_income
    """), {"t": today}).mappings().first()
    return kpi
