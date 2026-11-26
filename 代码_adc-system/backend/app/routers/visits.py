# -*- coding: utf-8 -*-
"""UC4 治疗记录 / UC5 开具结算单。

口径：明细金额 = 标准单位数量 × 标准单价；结算单总额 = 明细金额之和（UC5 业务规则）。
自定义项目须先经 UC13 进入治疗目录再引用（is_custom=1 标记）。
"""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import get_current, require_menu

router = APIRouter(prefix="/api/visits", tags=["05 就诊与结算"])


def _next_id(db: Session, table: str, col: str, prefix: str, width: int) -> str:
    cur = db.execute(text(f"SELECT MAX({col}) FROM {table}")).scalar()
    n = int(cur[len(prefix):]) + 1 if cur else 1
    return f"{prefix}{n:0{width}d}"


def _visit(db: Session, vid: str) -> dict:
    row = db.execute(text("""
        SELECT v.*, p.name AS patient_name, p.phone AS patient_phone,
               e.name AS doctor_name, a.appt_time, a.clinic_id
        FROM t_visit_record v
        JOIN t_patient p ON p.patient_id = v.patient_id
        JOIN t_employee e ON e.employee_id = v.employee_id
        LEFT JOIN t_appointment a ON a.appt_id = v.appt_id
        WHERE v.visit_id = :v
    """), {"v": vid}).mappings().first()
    if not row:
        raise HTTPException(404, "就诊记录不存在")
    details = db.execute(text("""
        SELECT detail_id, treat_id, treat_name, std_unit_qty, std_unit_price,
               ROUND(std_unit_qty * std_unit_price, 2) AS amount, is_custom
        FROM t_treatment_detail WHERE visit_id=:v ORDER BY detail_id
    """), {"v": vid}).mappings().all()
    inv = db.execute(text("""
        SELECT invoice_id, total_price, invoice_time FROM t_invoice WHERE visit_id=:v
    """), {"v": vid}).mappings().first()
    return {"visit": row, "details": details, "invoice": inv,
            "detail_total": float(sum(d["amount"] for d in details))}


@router.get("", summary="就诊记录列表")
def list_visits(date_from: Optional[date] = None, date_to: Optional[date] = None,
                employee_id: Optional[str] = None, patient_id: Optional[str] = None,
                keyword: str = "", page: int = 1, size: int = 20,
                db: Session = Depends(get_db), _=Depends(get_current)):
    conds, params = ["1=1"], {"off": (page - 1) * size, "lim": size}
    if date_from:
        conds.append("v.visit_date >= :d1"); params["d1"] = date_from
    if date_to:
        conds.append("v.visit_date <= :d2"); params["d2"] = date_to
    if employee_id:
        conds.append("v.employee_id = :eid"); params["eid"] = employee_id
    if patient_id:
        conds.append("v.patient_id = :pid"); params["pid"] = patient_id
    if keyword.strip():
        conds.append("(p.name LIKE :kw OR v.visit_id LIKE :kw)")
        params["kw"] = f"%{keyword.strip()}%"
    where = " AND ".join(conds)
    total = db.execute(text(f"""
        SELECT COUNT(*) FROM t_visit_record v JOIN t_patient p ON p.patient_id=v.patient_id
        WHERE {where}
    """), params).scalar()
    rows = db.execute(text(f"""
        SELECT v.visit_id, v.visit_date, v.patient_id, v.employee_id, v.problem_note,
               p.name AS patient_name, e.name AS doctor_name,
               (SELECT COUNT(*) FROM t_treatment_detail d WHERE d.visit_id=v.visit_id) AS detail_cnt,
               (SELECT ROUND(SUM(d.std_unit_qty*d.std_unit_price),2)
                  FROM t_treatment_detail d WHERE d.visit_id=v.visit_id) AS total_amount,
               (SELECT i.invoice_id FROM t_invoice i WHERE i.visit_id=v.visit_id) AS invoice_id
        FROM t_visit_record v
        JOIN t_patient p ON p.patient_id = v.patient_id
        JOIN t_employee e ON e.employee_id = v.employee_id
        WHERE {where} ORDER BY v.visit_date DESC, v.visit_id DESC LIMIT :off, :lim
    """), params).mappings().all()
    return {"total": total, "page": page, "size": size, "items": rows}


@router.get("/{vid}", summary="就诊详情（明细 + 结算单）")
def get_visit(vid: str, db: Session = Depends(get_db), _=Depends(get_current)):
    return _visit(db, vid)


class DetailIn(BaseModel):
    treat_id: str = Field(..., description="治疗项目编号，须已在 UC13 目录中")
    qty: float = Field(1, gt=0, description="标准单位数量")
    unit_price: Optional[float] = Field(None, description="留空取目录标准价；覆盖须说明原因")
    is_custom: int = Field(0, description="1 = 本次自定义/新增项目")


@router.post("/{vid}/details", summary="添加治疗明细（UC4）")
def add_detail(vid: str, body: DetailIn, db: Session = Depends(get_db),
               user: dict = Depends(require_menu("visit"))):
    v = db.execute(text("SELECT 1 FROM t_visit_record WHERE visit_id=:v"), {"v": vid}).scalar()
    if not v:
        raise HTTPException(404, "就诊记录不存在")
    cat = db.execute(text("""
        SELECT treat_name, std_unit_price, status FROM t_treatment_catalog WHERE treat_id=:t
    """), {"t": body.treat_id}).mappings().first()
    if not cat:
        raise HTTPException(400, "治疗项目不在标准目录中，请先由 UC13 审核入库")
    if cat["status"] != "1":
        raise HTTPException(400, "该治疗项目已停用")
    price = float(body.unit_price) if body.unit_price is not None else float(cat["std_unit_price"])
    is_custom = 1 if (body.is_custom or body.unit_price is not None) else 0

    did = _next_id(db, "t_treatment_detail", "detail_id", "D", 5)
    db.execute(text("""
        INSERT INTO t_treatment_detail
            (detail_id, visit_id, treat_id, treat_name, std_unit_qty, std_unit_price, is_custom)
        VALUES (:d, :v, :t, :n, :q, :p, :c)
    """), {"d": did, "v": vid, "t": body.treat_id, "n": cat["treat_name"],
           "q": body.qty, "p": price, "c": is_custom})
    db.execute(text("""INSERT INTO t_operation_log (log_id, employee_id, action, op_time)
                       VALUES (:l, :e, :a, NOW())"""),
               {"l": _next_id(db, "t_operation_log", "log_id", "LG", 4), "e": user["employee_id"],
                "a": f"UC4 记录治疗 {vid} {cat['treat_name']} ×{body.qty}"})
    db.commit()
    return {"detail_id": did, "amount": round(body.qty * price, 2), "msg": "已记录"}


@router.delete("/{vid}/details/{did}", summary="删除治疗明细（未开票前）")
def del_detail(vid: str, did: str, db: Session = Depends(get_db), _=Depends(get_current)):
    if db.execute(text("SELECT 1 FROM t_invoice WHERE visit_id=:v"), {"v": vid}).scalar():
        raise HTTPException(400, "该就诊已开票，不能删除明细，请先作废结算单")
    db.execute(text("DELETE FROM t_treatment_detail WHERE visit_id=:v AND detail_id=:d"),
               {"v": vid, "d": did})
    db.commit()
    return {"msg": "已删除"}


@router.post("/{vid}/invoice", summary="开具结算单（UC5，1:1）")
def create_invoice(vid: str, db: Session = Depends(get_db),
                   user: dict = Depends(require_menu("invoice"))):
    data = _visit(db, vid)
    if data["invoice"]:
        raise HTTPException(400, f"该就诊已开票（{data['invoice']['invoice_id']}），就诊与结算单 1:1")
    if not data["details"]:
        raise HTTPException(400, "没有治疗明细，无法开票")
    total = round(float(data["detail_total"]), 2)

    iid = _next_id(db, "t_invoice", "invoice_id", "I", 5)
    db.execute(text("""
        INSERT INTO t_invoice (invoice_id, visit_id, total_price, invoice_time)
        VALUES (:i, :v, :t, NOW())
    """), {"i": iid, "v": vid, "t": total})
    for ln, d in enumerate(data["details"], 1):
        db.execute(text("""
            INSERT INTO t_invoice_line
                (invoice_id, line_no, detail_id, treat_name, unit_qty, unit_price, subtotal)
            VALUES (:i, :ln, :d, :n, :q, :p, :s)
        """), {"i": iid, "ln": ln, "d": d["detail_id"], "n": d["treat_name"],
               "q": d["std_unit_qty"], "p": d["std_unit_price"], "s": d["amount"]})
    db.execute(text("""INSERT INTO t_operation_log (log_id, employee_id, action, op_time)
                       VALUES (:l, :e, :a, NOW())"""),
               {"l": _next_id(db, "t_operation_log", "log_id", "LG", 4), "e": user["employee_id"],
                "a": f"UC5 开票 {iid}，就诊 {vid}，金额 {total}"})
    db.commit()
    return {"invoice_id": iid, "total_price": total, "lines": len(data["details"])}


@router.get("/{vid}/invoice", summary="查看结算单行项目")
def get_invoice(vid: str, db: Session = Depends(get_db), _=Depends(get_current)):
    inv = db.execute(text("SELECT * FROM t_invoice WHERE visit_id=:v"), {"v": vid}).mappings().first()
    if not inv:
        raise HTTPException(404, "该就诊尚未开票")
    lines = db.execute(text("""
        SELECT line_no, detail_id, treat_name, unit_qty, unit_price, subtotal
        FROM t_invoice_line WHERE invoice_id=:i ORDER BY line_no
    """), {"i": inv["invoice_id"]}).mappings().all()
    return {"invoice": inv, "lines": lines,
            "check": round(float(sum(l["subtotal"] for l in lines)), 2) == float(inv["total_price"])}
