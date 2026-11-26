# -*- coding: utf-8 -*-
"""SQLAlchemy ORM 模型：22 张表，字段与《系统分析与设计》第九章逐字对应。"""
from sqlalchemy import (BigInteger, CheckConstraint, Column, Date, DateTime, ForeignKey,
                        Integer, Numeric, SmallInteger, String, Text, UniqueConstraint)
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class Patient(Base):
    """1. 患者表 t_patient"""
    __tablename__ = "t_patient"
    patient_id = Column(String(20), primary_key=True, comment="患者账号，系统分配（案例：致电预约时分配账号）")
    name = Column(String(50), nullable=False, comment="姓名")
    birth_date = Column(Date, comment="出生日期")
    bill_address = Column(String(200), comment="账单地址")
    phone = Column(String(20), nullable=False, comment="电话")
    email = Column(String(100), comment="邮箱，可选项（ UC1 业务规则 2 ）")
    emerg_contact_name = Column(String(50), comment="紧急联系人姓名")
    emerg_contact_phone = Column(String(20), comment="紧急联系人电话")

class Allergy(Base):
    """2. 过敏症表 t_allergy（字典表）"""
    __tablename__ = "t_allergy"
    allergy_id = Column(String(10), primary_key=True, comment="过敏症编号")
    allergy_name = Column(String(30), nullable=False, comment="乳胶 / 麻醉剂 / 金属 / 树脂 / 其他")

class Employee(Base):
    """3. 员工表 t_employee（牙医及全体员工）"""
    __tablename__ = "t_employee"
    employee_id = Column(String(20), primary_key=True, comment="员工编号，系统分配，全员唯一（UC6 业务规则 1）")
    name = Column(String(50), nullable=False, comment="姓名")
    birth_date = Column(Date, comment="出生日期（牙医岗位必填）")
    home_address = Column(String(200), comment="家庭住址（牙医岗位必填）")
    phone = Column(String(20), nullable=False, comment="电话")
    email = Column(String(100), comment="电子邮箱")
    position = Column(String(20), nullable=False, comment="岗位：牙医 / 前台客服 / 财务 / CEO / 系统管理员；排班、资质、接诊、业绩核算仅对“牙医”岗位生效")

class Qualification(Base):
    """4. 资质表 t_qualification（字典表）"""
    __tablename__ = "t_qualification"
    qual_id = Column(String(10), primary_key=True, comment="资质编号")
    qual_name = Column(String(50), nullable=False, comment="牙髓病学 / 口腔病理学 / 口腔放射学 / 儿科等")
    issue_info = Column(String(200), comment="发证信息")

class Clinic(Base):
    """5. 诊所表 t_clinic"""
    __tablename__ = "t_clinic"
    clinic_id = Column(String(10), primary_key=True, comment="诊所编号，唯一（ UC11 业务规则 1 ）")
    post_address = Column(String(200), nullable=False, comment="邮政地址")
    manager_name = Column(String(50), nullable=False, comment="主管姓名")
    phone = Column(String(20), nullable=False, comment="电话")
    email = Column(String(100), comment="电子邮箱")
    office_area = Column(Numeric(8, 2), nullable=False, comment="办公面积（ ㎡ ）")
    status = Column(String(1), nullable=False, comment="1 启用 / 0 停用；已产生就诊记录的诊所不可删除只可停用（ UC11 业务规则 2 ）")

class Role(Base):
    """6. 角色表 t_role"""
    __tablename__ = "t_role"
    role_id = Column(String(10), primary_key=True, comment="角色编号")
    role_name = Column(String(50), nullable=False, comment="系统管理员 / 前台客服 / 牙医 /CEO/ 财务")
    status = Column(String(1), nullable=False, comment="1 启用 / 0 停用")

class Menu(Base):
    """7. 菜单表 t_menu（定义系统功能菜单，经角色菜单表授权）"""
    __tablename__ = "t_menu"
    menu_id = Column(String(10), primary_key=True, comment="菜单编号")
    menu_name = Column(String(50), nullable=False, comment="预约 / 建档 / 就诊记录 / 开票 / 资质排班 / 报表 / 主数据")
    menu_type = Column(String(1), nullable=False, comment="0 目录 / 1 菜单 / 2 按钮")
    perm_code = Column(String(50), unique=True, nullable=False, comment="权限唯一标识")
    parent_id = Column(String(10), ForeignKey("t_menu.menu_id"), comment="父菜单，顶级为空")

class Appointment(Base):
    """8. 预约表 t_appointment"""
    __tablename__ = "t_appointment"
    __table_args__ = (CheckConstraint("visited + no_show + cancel_flag <= 1", name="ck_appt_tristate"),)
    appt_id = Column(String(20), primary_key=True, comment="预约号")
    patient_id = Column(String(20), ForeignKey("t_patient.patient_id"), nullable=False, comment="患者账号")
    employee_id = Column(String(20), ForeignKey("t_employee.employee_id"), nullable=False, comment="接诊牙医（员工编号，岗位=牙医）")
    clinic_id = Column(String(10), ForeignKey("t_clinic.clinic_id"), nullable=False, comment="就诊诊所")
    schedule_id = Column(String(20), ForeignKey("t_schedule.schedule_id"), nullable=False, comment="排班号；预约时段须落在该排班时段内（UC1 业务规则 4）")
    appt_time = Column(DateTime, nullable=False, comment="预约日期时间；由 schedule_id 关联排班校验，须落在该牙医在该诊所的排班时段内（UC1 业务规则 4）")
    visited = Column(SmallInteger, nullable=False, default=0, comment="默认 0 ；到诊登记更新为 1 （ UC1 业务规则 3 、 UC3 业务规则 1 ）")
    no_show = Column(SmallInteger, nullable=False, default=0, comment="默认 0；1=爽约，计入取消率统计（UC3 扩展 3a）；爽约记录不可删除，仅可备注原因（UC3 业务规则 2）")
    cancel_flag = Column(SmallInteger, nullable=False, default=0, comment="默认 0；1=患者已取消（UC1 扩展 10a），不计入爽约；与 visited、no_show 互斥（CHECK 约束）")
    cancel_time = Column(DateTime, comment="取消时间")
    cancel_reason = Column(String(200), comment="取消/爽约原因备注（UC3 业务规则 2：记录不可删除，仅可补充原因）")

class VisitRecord(Base):
    """9. 就诊记录表 t_visit_record"""
    __tablename__ = "t_visit_record"
    visit_id = Column(String(20), primary_key=True, comment="就诊号")
    appt_id = Column(String(20), ForeignKey("t_appointment.appt_id"), unique=True, nullable=False, comment="预约号；预约与就诊 1:1")
    patient_id = Column(String(20), ForeignKey("t_patient.patient_id"), nullable=False, comment="患者账号")
    employee_id = Column(String(20), ForeignKey("t_employee.employee_id"), nullable=False, comment="接诊牙医（员工编号）")
    visit_date = Column(Date, nullable=False, comment="就诊日期")
    problem_note = Column(String(500), comment="问题与特殊需求")

class TreatmentDetail(Base):
    """10. 治疗明细表 t_treatment_detail"""
    __tablename__ = "t_treatment_detail"
    detail_id = Column(String(20), primary_key=True, comment="明细编号")
    visit_id = Column(String(20), ForeignKey("t_visit_record.visit_id"), nullable=False, comment="就诊号")
    treat_id = Column(String(10), ForeignKey("t_treatment_catalog.treat_id"), nullable=False, comment="引用治疗项目目录；自定义暂存项为独立编码")
    treat_name = Column(String(100), nullable=False, comment="治疗名称（洗牙 /X 光 / 抛光 / 植牙 / 牙桥 / 牙冠等）")
    std_unit_qty = Column(Numeric(8, 2), nullable=False, comment="标准单位数量，缺一不可（ UC4 业务规则 2 ）")
    std_unit_price = Column(Numeric(10, 2), nullable=False, comment="标准单位价格")
    is_custom = Column(SmallInteger, default=0, comment="1= 自定义暂存项（标准目录不存在， UC4 扩展 5a ）")

class Invoice(Base):
    """11. 结算单表 t_invoice"""
    __tablename__ = "t_invoice"
    invoice_id = Column(String(20), primary_key=True, comment="单号，唯一")
    visit_id = Column(String(20), ForeignKey("t_visit_record.visit_id"), unique=True, nullable=False, comment="就诊号；结算单与就诊 1:1 ，不可拆分合并（ UC5 业务规则 1 ）")
    total_price = Column(Numeric(12, 2), nullable=False, comment="总价 = Σ （单位数量 × 单位价格）（ UC5 基本路径 5 ）")
    invoice_time = Column(DateTime, nullable=False, comment="开票时间")

class InvoiceLine(Base):
    """12. 结算单行项目表 t_invoice_line"""
    __tablename__ = "t_invoice_line"
    invoice_id = Column(String(20), ForeignKey("t_invoice.invoice_id"), primary_key=True, comment="单号")
    line_no = Column(Integer, primary_key=True, comment="行号")
    detail_id = Column(String(20), ForeignKey("t_treatment_detail.detail_id"), comment="来源治疗明细，行项目可逐条回溯（UC5 业务规则 2）")
    treat_name = Column(String(100), nullable=False, comment="治疗名称，数据取自就诊治疗记录（ UC5 业务规则 2 ）")
    unit_qty = Column(Numeric(8, 2), nullable=False, comment="施用单位数量")
    unit_price = Column(Numeric(10, 2), nullable=False, comment="单位价格")
    subtotal = Column(Numeric(12, 2), nullable=False, comment="小计 = 单位数量 × 单位价格")

class QuarterPerformance(Base):
    """13. 季度业绩表 t_quarter_performance"""
    __tablename__ = "t_quarter_performance"
    __table_args__ = (UniqueConstraint("employee_id", "quarter", name="uk_perf_emp_quarter"),)
    perf_id = Column(String(20), primary_key=True, comment="业绩编号")
    employee_id = Column(String(20), ForeignKey("t_employee.employee_id"), nullable=False, comment="牙医员工编号")
    quarter = Column(String(6), nullable=False, comment="如 2026Q3；与 employee_id 组成 UNIQUE(employee_id, quarter)，防止重复季度业绩")
    income = Column(Numeric(12, 2), nullable=False, comment="收入，仅统计 visited=1 的就诊（ UC9 业务规则 1 ）")
    supply_cost = Column(Numeric(12, 2), nullable=False, comment="医疗用品成本，取自 t_cost_record 按（员工，季度，成本类型）归集（UC9 业务规则 4）")
    opex_cost = Column(Numeric(12, 2), nullable=False, comment="运营费用，取自 t_cost_record 按（员工，季度，成本类型）归集（UC9 业务规则 4）")
    net_profit = Column(Numeric(12, 2), nullable=False, comment="净利润 = 收入 − 成本 − 运营费用，系统计算不允许手工修改（ UC9 业务规则 2 ）")
    bonus_fund = Column(Numeric(12, 2), nullable=False, comment="激励基金 = 净利润 × 10%")
    approve_status = Column(String(1), nullable=False, comment="0 待审批 / 1 已审批；未经 CEO 审批不得登记发放（ UC10 业务规则 2 ）")

class Incentive(Base):
    """14. 激励发放表 t_incentive"""
    __tablename__ = "t_incentive"
    incentive_id = Column(String(20), primary_key=True, comment="发放编号")
    perf_id = Column(String(20), ForeignKey("t_quarter_performance.perf_id"), nullable=False, comment="对应季度业绩")
    amount = Column(Numeric(12, 2), nullable=False, comment="发放金额；单笔不得超过该期应发激励基金余额，分期发放累计不得超过 bonus_fund（UC10 扩展 2a）")
    pay_date = Column(Date, nullable=False, comment="发放日期")
    status = Column(String(1), nullable=False, comment="0 待发放 / 1 已发放")
    operator_id = Column(String(20), ForeignKey("t_employee.employee_id"), nullable=False, comment="经办人（财务员工编号）")

class CostRecord(Base):
    """15. 成本记录表 t_cost_record（医疗用品成本与运营费用的录入来源）"""
    __tablename__ = "t_cost_record"
    cost_id = Column(String(20), primary_key=True, comment="成本记录编号")
    employee_id = Column(String(20), ForeignKey("t_employee.employee_id"), comment="归属牙医（员工编号）；诊所公共费用可为空")
    clinic_id = Column(String(10), ForeignKey("t_clinic.clinic_id"), nullable=False, comment="归属诊所")
    cost_type = Column(String(1), nullable=False, comment="1=医疗用品成本 2=运营费用")
    period = Column(String(6), nullable=False, comment="归属季度，如 2026Q3")
    amount = Column(Numeric(12, 2), nullable=False, comment="金额")
    record_date = Column(Date, nullable=False, comment="录入日期")
    operator_id = Column(String(20), ForeignKey("t_employee.employee_id"), nullable=False, comment="录入人（财务员工编号）")

class PatientAllergy(Base):
    """16. 患者过敏症表 t_patient_allergy（患者 m—n 过敏症）"""
    __tablename__ = "t_patient_allergy"
    patient_id = Column(String(20), ForeignKey("t_patient.patient_id"), primary_key=True, comment="患者账号")
    allergy_id = Column(String(10), ForeignKey("t_allergy.allergy_id"), primary_key=True, comment="过敏症编号")
    record_time = Column(DateTime, nullable=False, comment="登记时间；过敏症逐条记录，不得合并省略（ UC1 业务规则 1 ）")

class DentistQualification(Base):
    """17. 牙医资质表 t_dentist_qualification（牙医 m—n 资质）"""
    __tablename__ = "t_dentist_qualification"
    employee_id = Column(String(20), ForeignKey("t_employee.employee_id"), primary_key=True, comment="员工编号（牙医）")
    qual_id = Column(String(10), ForeignKey("t_qualification.qual_id"), primary_key=True, comment="资质编号；已持有则提示重复不重复登记（ UC7 扩展 3a ）")
    record_date = Column(Date, nullable=False, comment="登记日期")

class Schedule(Base):
    """18. 排班表 t_schedule（牙医 m—n 诊所）"""
    __tablename__ = "t_schedule"
    schedule_id = Column(String(20), primary_key=True, comment="排班号")
    employee_id = Column(String(20), ForeignKey("t_employee.employee_id"), nullable=False, comment="牙医（员工编号，岗位=牙医）")
    clinic_id = Column(String(10), ForeignKey("t_clinic.clinic_id"), nullable=False, comment="诊所编号")
    work_date = Column(Date, nullable=False, comment="日期")
    start_time = Column(DateTime, nullable=False, comment="排班开始时间；预约时间须落在 [start_time, end_time) 内（UC1 业务规则 4、UC8）")
    end_time = Column(DateTime, nullable=False, comment="排班结束时间；与 start_time 共同构成可预约时段")

class EmployeeRole(Base):
    """19. 员工角色表 t_employee_role（员工 m—n 角色）"""
    __tablename__ = "t_employee_role"
    employee_id = Column(String(20), ForeignKey("t_employee.employee_id"), primary_key=True, comment="员工编号")
    role_id = Column(String(10), ForeignKey("t_role.role_id"), primary_key=True, comment="角色编号")

class RoleMenu(Base):
    """20. 角色菜单表 t_role_menu（角色 m—n 菜单）"""
    __tablename__ = "t_role_menu"
    role_id = Column(String(10), ForeignKey("t_role.role_id"), primary_key=True, comment="角色编号")
    menu_id = Column(String(10), ForeignKey("t_menu.menu_id"), primary_key=True, comment="菜单编号")
    enabled = Column(String(1), nullable=False, comment="1 可用 / 0 禁用；对应 UC12：权限=员工编号+角色，经“角色→菜单”解析落地")

class OperationLog(Base):
    """21. 操作日志表 t_operation_log（补充表——用于操作留痕）"""
    __tablename__ = "t_operation_log"
    log_id = Column(String(20), primary_key=True, comment="日志编号")
    employee_id = Column(String(20), ForeignKey("t_employee.employee_id"), nullable=False, comment="操作人（员工编号）")
    action = Column(String(200), nullable=False, comment="操作内容（如'查看 2026Q3 业绩报表''修改员工 E023 权限'）")
    op_time = Column(DateTime, nullable=False, comment="操作时间，系统自动记录")

class TreatmentCatalog(Base):
    """22. 治疗项目目录表 t_treatment_catalog（标准目录，对应 UC13）"""
    __tablename__ = "t_treatment_catalog"
    treat_id = Column(String(10), primary_key=True, comment="治疗项目编号")
    treat_code = Column(String(30), unique=True, nullable=False, comment="治疗编码（如 HYG001）")
    treat_name = Column(String(100), nullable=False, comment="治疗项目名称（洗牙/X光/抛光/植牙等）")
    std_unit_price = Column(Numeric(10, 2), nullable=False, comment="标准单位价格，UC4/UC5 引用")
    category = Column(String(50), nullable=False, comment="分类（预防/修复/外科/影像等）")
    status = Column(String(1), nullable=False, comment="1 启用 / 0 停用；已引用项目只可停用")
