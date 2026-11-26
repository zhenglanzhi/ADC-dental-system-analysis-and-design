# -*- coding: utf-8 -*-
"""ADC 牙科连锁管理系统 · 后端入口"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.database import engine
from .models import Base  # noqa: F401  确保 22 张表模型被加载
from .routers import appointments, auth, costs, dicts, employees, patients, portal, reports, schedules, visits

app = FastAPI(
    title="ADC 牙科连锁综合管理系统",
    description="系统分析与设计（信管T2401 郑兰芝 8102240318）\n\n"
                "覆盖 UC1 预约、UC2 建档、UC3 到诊/爽约/取消、UC4 治疗记录、UC5 开票、"
                "UC9 业绩报表、UC10 激励发放、UC12 权限、UC13 治疗目录、UC14 成本录入。\n\n"
                "演示账号：E005 前台 / E008 牙医 / E003 财务 / E002 管理员 / E001 CEO，"
                "统一口令 adc123456",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173",
                   "http://localhost:4173", "http://127.0.0.1:4173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for m in (auth, dicts, patients, employees, schedules,
          appointments, visits, costs, reports, portal):
    app.include_router(m.router)


@app.get("/api/health", tags=["99 系统"], summary="健康检查")
def health():
    from sqlalchemy import text
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        return {"status": "ok", "database": f"error: {type(e).__name__}"}


@app.get("/", include_in_schema=False)
def root():
    return {"service": "ADC 牙科连锁综合管理系统 API", "docs": "/docs"}
