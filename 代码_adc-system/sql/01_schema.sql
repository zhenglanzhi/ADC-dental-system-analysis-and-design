-- ============================================================
-- ADC 牙科连锁综合管理系统 · 数据层建表脚本
-- 依据《郑兰芝-系统分析与设计-终稿》第九章 22 张表设计
-- MySQL 8.0 / InnoDB / utf8mb4
-- ============================================================

DROP DATABASE IF EXISTS adc_dental;
CREATE DATABASE adc_dental DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE adc_dental;

-- 2. 过敏症表 t_allergy（字典表）
CREATE TABLE `t_allergy` (
  `allergy_id` VARCHAR(10) NOT NULL COMMENT '过敏症编号',
  `allergy_name` VARCHAR(30) NOT NULL COMMENT '乳胶 / 麻醉剂 / 金属 / 树脂 / 其他',
  PRIMARY KEY (`allergy_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='过敏症字典表';

-- 4. 资质表 t_qualification（字典表）
CREATE TABLE `t_qualification` (
  `qual_id` VARCHAR(10) NOT NULL COMMENT '资质编号',
  `qual_name` VARCHAR(50) NOT NULL COMMENT '牙髓病学 / 口腔病理学 / 口腔放射学 / 儿科等',
  `issue_info` VARCHAR(200) NULL COMMENT '发证信息',
  PRIMARY KEY (`qual_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='资质字典表';

-- 6. 角色表 t_role
CREATE TABLE `t_role` (
  `role_id` VARCHAR(10) NOT NULL COMMENT '角色编号',
  `role_name` VARCHAR(50) NOT NULL COMMENT '系统管理员 / 前台客服 / 牙医 /CEO/ 财务',
  `status` CHAR(1) NOT NULL DEFAULT '1' COMMENT '1 启用 / 0 停用',
  PRIMARY KEY (`role_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='角色表';

-- 7. 菜单表 t_menu（定义系统功能菜单，经角色菜单表授权）
CREATE TABLE `t_menu` (
  `menu_id` VARCHAR(10) NOT NULL COMMENT '菜单编号',
  `menu_name` VARCHAR(50) NOT NULL COMMENT '预约 / 建档 / 就诊记录 / 开票 / 资质排班 / 报表 / 主数据',
  `menu_type` CHAR(1) NOT NULL DEFAULT '1' COMMENT '0 目录 / 1 菜单 / 2 按钮',
  `perm_code` VARCHAR(50) NOT NULL COMMENT '权限唯一标识',
  `parent_id` VARCHAR(10) NULL COMMENT '父菜单，顶级为空',
  PRIMARY KEY (`menu_id`),
  UNIQUE KEY `uk_menu_perm_code` (`perm_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='菜单表';

-- 5. 诊所表 t_clinic
CREATE TABLE `t_clinic` (
  `clinic_id` VARCHAR(10) NOT NULL COMMENT '诊所编号，唯一（ UC11 业务规则 1 ）',
  `post_address` VARCHAR(200) NOT NULL COMMENT '邮政地址',
  `manager_name` VARCHAR(50) NOT NULL COMMENT '主管姓名',
  `phone` VARCHAR(20) NOT NULL COMMENT '电话',
  `email` VARCHAR(100) NULL COMMENT '电子邮箱',
  `office_area` DECIMAL(8,2) NOT NULL COMMENT '办公面积（ ㎡ ）',
  `status` CHAR(1) NOT NULL DEFAULT '1' COMMENT '1 启用 / 0 停用；已产生就诊记录的诊所不可删除只可停用（ UC11 业务规则 2 ）',
  PRIMARY KEY (`clinic_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='诊所表';

-- 3. 员工表 t_employee（牙医及全体员工）
CREATE TABLE `t_employee` (
  `employee_id` VARCHAR(20) NOT NULL COMMENT '员工编号，系统分配，全员唯一（UC6 业务规则 1）',
  `name` VARCHAR(50) NOT NULL COMMENT '姓名',
  `birth_date` DATE NULL COMMENT '出生日期（牙医岗位必填）',
  `home_address` VARCHAR(200) NULL COMMENT '家庭住址（牙医岗位必填）',
  `phone` VARCHAR(20) NOT NULL COMMENT '电话',
  `email` VARCHAR(100) NULL COMMENT '电子邮箱',
  `position` VARCHAR(20) NOT NULL COMMENT '岗位：牙医 / 前台客服 / 财务 / CEO / 系统管理员；排班、资质、接诊、业绩核算仅对“牙医”岗位生效',
  PRIMARY KEY (`employee_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='员工表';

-- 1. 患者表 t_patient
CREATE TABLE `t_patient` (
  `patient_id` VARCHAR(20) NOT NULL COMMENT '患者账号，系统分配（案例：致电预约时分配账号）',
  `name` VARCHAR(50) NOT NULL COMMENT '姓名',
  `birth_date` DATE NULL COMMENT '出生日期',
  `bill_address` VARCHAR(200) NULL COMMENT '账单地址',
  `phone` VARCHAR(20) NOT NULL COMMENT '电话',
  `email` VARCHAR(100) NULL COMMENT '邮箱，可选项（ UC1 业务规则 2 ）',
  `emerg_contact_name` VARCHAR(50) NULL COMMENT '紧急联系人姓名',
  `emerg_contact_phone` VARCHAR(20) NULL COMMENT '紧急联系人电话',
  PRIMARY KEY (`patient_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='患者表';

-- 22. 治疗项目目录表 t_treatment_catalog（标准目录，对应 UC13）
CREATE TABLE `t_treatment_catalog` (
  `treat_id` VARCHAR(10) NOT NULL COMMENT '治疗项目编号',
  `treat_code` VARCHAR(30) NOT NULL COMMENT '治疗编码（如 HYG001）',
  `treat_name` VARCHAR(100) NOT NULL COMMENT '治疗项目名称（洗牙/X光/抛光/植牙等）',
  `std_unit_price` DECIMAL(10,2) NOT NULL COMMENT '标准单位价格，UC4/UC5 引用',
  `category` VARCHAR(50) NOT NULL COMMENT '分类（预防/修复/外科/影像等）',
  `status` CHAR(1) NOT NULL DEFAULT '1' COMMENT '1 启用 / 0 停用；已引用项目只可停用',
  PRIMARY KEY (`treat_id`),
  UNIQUE KEY `uk_treatment_catalog_treat_code` (`treat_code`),
  UNIQUE KEY `uk_catalog_code` (treat_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='治疗项目目录表';

-- 16. 患者过敏症表 t_patient_allergy（患者 m—n 过敏症）
CREATE TABLE `t_patient_allergy` (
  `patient_id` VARCHAR(20) NOT NULL COMMENT '患者账号',
  `allergy_id` VARCHAR(10) NOT NULL COMMENT '过敏症编号',
  `record_time` DATETIME NOT NULL COMMENT '登记时间；过敏症逐条记录，不得合并省略（ UC1 业务规则 1 ）',
  PRIMARY KEY (`patient_id`, `allergy_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='患者过敏症关联表';

-- 17. 牙医资质表 t_dentist_qualification（牙医 m—n 资质）
CREATE TABLE `t_dentist_qualification` (
  `employee_id` VARCHAR(20) NOT NULL COMMENT '员工编号（牙医）',
  `qual_id` VARCHAR(10) NOT NULL COMMENT '资质编号；已持有则提示重复不重复登记（ UC7 扩展 3a ）',
  `record_date` DATE NOT NULL COMMENT '登记日期',
  PRIMARY KEY (`employee_id`, `qual_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='牙医资质关联表';

-- 18. 排班表 t_schedule（牙医 m—n 诊所）
CREATE TABLE `t_schedule` (
  `schedule_id` VARCHAR(20) NOT NULL COMMENT '排班号',
  `employee_id` VARCHAR(20) NOT NULL COMMENT '牙医（员工编号，岗位=牙医）',
  `clinic_id` VARCHAR(10) NOT NULL COMMENT '诊所编号',
  `work_date` DATE NOT NULL COMMENT '日期',
  `start_time` DATETIME NOT NULL COMMENT '排班开始时间；预约时间须落在 [start_time, end_time) 内（UC1 业务规则 4、UC8）',
  `end_time` DATETIME NOT NULL COMMENT '排班结束时间；与 start_time 共同构成可预约时段',
  PRIMARY KEY (`schedule_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='排班表';

-- 19. 员工角色表 t_employee_role（员工 m—n 角色）
CREATE TABLE `t_employee_role` (
  `employee_id` VARCHAR(20) NOT NULL COMMENT '员工编号',
  `role_id` VARCHAR(10) NOT NULL COMMENT '角色编号',
  PRIMARY KEY (`employee_id`, `role_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='员工角色关联表';

-- 20. 角色菜单表 t_role_menu（角色 m—n 菜单）
CREATE TABLE `t_role_menu` (
  `role_id` VARCHAR(10) NOT NULL COMMENT '角色编号',
  `menu_id` VARCHAR(10) NOT NULL COMMENT '菜单编号',
  `enabled` CHAR(1) NOT NULL COMMENT '1 可用 / 0 禁用；对应 UC12：权限=员工编号+角色，经“角色→菜单”解析落地',
  PRIMARY KEY (`role_id`, `menu_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='角色菜单关联表';

-- 8. 预约表 t_appointment
CREATE TABLE `t_appointment` (
  `appt_id` VARCHAR(20) NOT NULL COMMENT '预约号',
  `patient_id` VARCHAR(20) NOT NULL COMMENT '患者账号',
  `employee_id` VARCHAR(20) NOT NULL COMMENT '接诊牙医（员工编号，岗位=牙医）',
  `clinic_id` VARCHAR(10) NOT NULL COMMENT '就诊诊所',
  `schedule_id` VARCHAR(20) NOT NULL COMMENT '排班号；预约时段须落在该排班时段内（UC1 业务规则 4）',
  `appt_time` DATETIME NOT NULL COMMENT '预约日期时间；由 schedule_id 关联排班校验，须落在该牙医在该诊所的排班时段内（UC1 业务规则 4）',
  `visited` TINYINT NOT NULL DEFAULT 0 COMMENT '默认 0 ；到诊登记更新为 1 （ UC1 业务规则 3 、 UC3 业务规则 1 ）',
  `no_show` TINYINT NOT NULL DEFAULT 0 COMMENT '默认 0；1=爽约，计入取消率统计（UC3 扩展 3a）；爽约记录不可删除，仅可备注原因（UC3 业务规则 2）',
  `cancel_flag` TINYINT NOT NULL DEFAULT 0 COMMENT '默认 0；1=患者已取消（UC1 扩展 10a），不计入爽约；与 visited、no_show 互斥（CHECK 约束）',
  `cancel_time` DATETIME NULL COMMENT '取消时间',
  `cancel_reason` VARCHAR(200) NULL COMMENT '取消/爽约原因备注（UC3 业务规则 2：记录不可删除，仅可补充原因）',
  PRIMARY KEY (`appt_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='预约表';

-- 9. 就诊记录表 t_visit_record
CREATE TABLE `t_visit_record` (
  `visit_id` VARCHAR(20) NOT NULL COMMENT '就诊号',
  `appt_id` VARCHAR(20) NOT NULL COMMENT '预约号；预约与就诊 1:1',
  `patient_id` VARCHAR(20) NOT NULL COMMENT '患者账号',
  `employee_id` VARCHAR(20) NOT NULL COMMENT '接诊牙医（员工编号）',
  `visit_date` DATE NOT NULL COMMENT '就诊日期',
  `problem_note` VARCHAR(500) NULL COMMENT '问题与特殊需求',
  PRIMARY KEY (`visit_id`),
  UNIQUE KEY `uk_visit_record_appt_id` (`appt_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='就诊记录表';

-- 10. 治疗明细表 t_treatment_detail
CREATE TABLE `t_treatment_detail` (
  `detail_id` VARCHAR(20) NOT NULL COMMENT '明细编号',
  `visit_id` VARCHAR(20) NOT NULL COMMENT '就诊号',
  `treat_id` VARCHAR(10) NOT NULL COMMENT '引用治疗项目目录；自定义暂存项为独立编码',
  `treat_name` VARCHAR(100) NOT NULL COMMENT '治疗名称（洗牙 /X 光 / 抛光 / 植牙 / 牙桥 / 牙冠等）',
  `std_unit_qty` DECIMAL(8,2) NOT NULL COMMENT '标准单位数量，缺一不可（ UC4 业务规则 2 ）',
  `std_unit_price` DECIMAL(10,2) NOT NULL COMMENT '标准单位价格',
  `is_custom` TINYINT NULL DEFAULT 0 COMMENT '1= 自定义暂存项（标准目录不存在， UC4 扩展 5a ）',
  PRIMARY KEY (`detail_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='治疗明细表';

-- 11. 结算单表 t_invoice
CREATE TABLE `t_invoice` (
  `invoice_id` VARCHAR(20) NOT NULL COMMENT '单号，唯一',
  `visit_id` VARCHAR(20) NOT NULL COMMENT '就诊号；结算单与就诊 1:1 ，不可拆分合并（ UC5 业务规则 1 ）',
  `total_price` DECIMAL(12,2) NOT NULL COMMENT '总价 = Σ （单位数量 × 单位价格）（ UC5 基本路径 5 ）',
  `invoice_time` DATETIME NOT NULL COMMENT '开票时间',
  PRIMARY KEY (`invoice_id`),
  UNIQUE KEY `uk_invoice_visit_id` (`visit_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='结算单表';

-- 12. 结算单行项目表 t_invoice_line
CREATE TABLE `t_invoice_line` (
  `invoice_id` VARCHAR(20) NOT NULL COMMENT '单号',
  `line_no` INT NOT NULL COMMENT '行号',
  `detail_id` VARCHAR(20) NULL COMMENT '来源治疗明细，行项目可逐条回溯（UC5 业务规则 2）',
  `treat_name` VARCHAR(100) NOT NULL COMMENT '治疗名称，数据取自就诊治疗记录（ UC5 业务规则 2 ）',
  `unit_qty` DECIMAL(8,2) NOT NULL COMMENT '施用单位数量',
  `unit_price` DECIMAL(10,2) NOT NULL COMMENT '单位价格',
  `subtotal` DECIMAL(12,2) NOT NULL COMMENT '小计 = 单位数量 × 单位价格',
  PRIMARY KEY (`invoice_id`, `line_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='结算单行项目表';

-- 13. 季度业绩表 t_quarter_performance
CREATE TABLE `t_quarter_performance` (
  `perf_id` VARCHAR(20) NOT NULL COMMENT '业绩编号',
  `employee_id` VARCHAR(20) NOT NULL COMMENT '牙医员工编号',
  `quarter` CHAR(6) NOT NULL COMMENT '如 2026Q3；与 employee_id 组成 UNIQUE(employee_id, quarter)，防止重复季度业绩',
  `income` DECIMAL(12,2) NOT NULL COMMENT '收入，仅统计 visited=1 的就诊（ UC9 业务规则 1 ）',
  `supply_cost` DECIMAL(12,2) NOT NULL COMMENT '医疗用品成本，取自 t_cost_record 按（员工，季度，成本类型）归集（UC9 业务规则 4）',
  `opex_cost` DECIMAL(12,2) NOT NULL COMMENT '运营费用，取自 t_cost_record 按（员工，季度，成本类型）归集（UC9 业务规则 4）',
  `net_profit` DECIMAL(12,2) NOT NULL COMMENT '净利润 = 收入 − 成本 − 运营费用，系统计算不允许手工修改（ UC9 业务规则 2 ）',
  `bonus_fund` DECIMAL(12,2) NOT NULL COMMENT '激励基金 = 净利润 × 10%',
  `approve_status` CHAR(1) NOT NULL DEFAULT '0' COMMENT '0 待审批 / 1 已审批；未经 CEO 审批不得登记发放（ UC10 业务规则 2 ）',
  PRIMARY KEY (`perf_id`),
  UNIQUE KEY `uk_perf_emp_quarter` (employee_id, quarter)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='季度业绩表';

-- 14. 激励发放表 t_incentive
CREATE TABLE `t_incentive` (
  `incentive_id` VARCHAR(20) NOT NULL COMMENT '发放编号',
  `perf_id` VARCHAR(20) NOT NULL COMMENT '对应季度业绩',
  `amount` DECIMAL(12,2) NOT NULL COMMENT '发放金额；单笔不得超过该期应发激励基金余额，分期发放累计不得超过 bonus_fund（UC10 扩展 2a）',
  `pay_date` DATE NOT NULL COMMENT '发放日期',
  `status` CHAR(1) NOT NULL DEFAULT '0' COMMENT '0 待发放 / 1 已发放',
  `operator_id` VARCHAR(20) NOT NULL COMMENT '经办人（财务员工编号）',
  PRIMARY KEY (`incentive_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='激励发放表';

-- 15. 成本记录表 t_cost_record（医疗用品成本与运营费用的录入来源）
CREATE TABLE `t_cost_record` (
  `cost_id` VARCHAR(20) NOT NULL COMMENT '成本记录编号',
  `employee_id` VARCHAR(20) NULL COMMENT '归属牙医（员工编号）；诊所公共费用可为空',
  `clinic_id` VARCHAR(10) NOT NULL COMMENT '归属诊所',
  `cost_type` CHAR(1) NOT NULL COMMENT '1=医疗用品成本 2=运营费用',
  `period` CHAR(6) NOT NULL COMMENT '归属季度，如 2026Q3',
  `amount` DECIMAL(12,2) NOT NULL COMMENT '金额',
  `record_date` DATE NOT NULL COMMENT '录入日期',
  `operator_id` VARCHAR(20) NOT NULL COMMENT '录入人（财务员工编号）',
  PRIMARY KEY (`cost_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='成本记录表';

-- 21. 操作日志表 t_operation_log（补充表——用于操作留痕）
CREATE TABLE `t_operation_log` (
  `log_id` VARCHAR(20) NOT NULL COMMENT '日志编号',
  `employee_id` VARCHAR(20) NOT NULL COMMENT '操作人（员工编号）',
  `action` VARCHAR(200) NOT NULL COMMENT '操作内容（如"查看 2026Q3 业绩报表""修改员工 E023 权限"）',
  `op_time` DATETIME NOT NULL COMMENT '操作时间，系统自动记录',
  PRIMARY KEY (`log_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='操作日志表';

-- 预约三态互斥：到诊 / 爽约 / 取消 至多一个为真（UC3 业务规则 2）
ALTER TABLE `t_appointment` ADD CONSTRAINT `ck_appt_tristate` CHECK (`visited` + `no_show` + `cancel_flag` <= 1);

-- ============================================================
-- 外键约束（统一追加，避免建表顺序依赖）
-- ============================================================
ALTER TABLE `t_menu` ADD CONSTRAINT `fk_menu_parent_id` FOREIGN KEY (`parent_id`) REFERENCES `t_menu` (`menu_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_patient_allergy` ADD CONSTRAINT `fk_patient_allergy_patient_id` FOREIGN KEY (`patient_id`) REFERENCES `t_patient` (`patient_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_patient_allergy` ADD CONSTRAINT `fk_patient_allergy_allergy_id` FOREIGN KEY (`allergy_id`) REFERENCES `t_allergy` (`allergy_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_dentist_qualification` ADD CONSTRAINT `fk_dentist_qualification_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `t_employee` (`employee_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_dentist_qualification` ADD CONSTRAINT `fk_dentist_qualification_qual_id` FOREIGN KEY (`qual_id`) REFERENCES `t_qualification` (`qual_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_schedule` ADD CONSTRAINT `fk_schedule_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `t_employee` (`employee_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_schedule` ADD CONSTRAINT `fk_schedule_clinic_id` FOREIGN KEY (`clinic_id`) REFERENCES `t_clinic` (`clinic_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_employee_role` ADD CONSTRAINT `fk_employee_role_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `t_employee` (`employee_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_employee_role` ADD CONSTRAINT `fk_employee_role_role_id` FOREIGN KEY (`role_id`) REFERENCES `t_role` (`role_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_role_menu` ADD CONSTRAINT `fk_role_menu_role_id` FOREIGN KEY (`role_id`) REFERENCES `t_role` (`role_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_role_menu` ADD CONSTRAINT `fk_role_menu_menu_id` FOREIGN KEY (`menu_id`) REFERENCES `t_menu` (`menu_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_appointment` ADD CONSTRAINT `fk_appointment_patient_id` FOREIGN KEY (`patient_id`) REFERENCES `t_patient` (`patient_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_appointment` ADD CONSTRAINT `fk_appointment_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `t_employee` (`employee_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_appointment` ADD CONSTRAINT `fk_appointment_clinic_id` FOREIGN KEY (`clinic_id`) REFERENCES `t_clinic` (`clinic_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_appointment` ADD CONSTRAINT `fk_appointment_schedule_id` FOREIGN KEY (`schedule_id`) REFERENCES `t_schedule` (`schedule_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_visit_record` ADD CONSTRAINT `fk_visit_record_appt_id` FOREIGN KEY (`appt_id`) REFERENCES `t_appointment` (`appt_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_visit_record` ADD CONSTRAINT `fk_visit_record_patient_id` FOREIGN KEY (`patient_id`) REFERENCES `t_patient` (`patient_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_visit_record` ADD CONSTRAINT `fk_visit_record_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `t_employee` (`employee_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_treatment_detail` ADD CONSTRAINT `fk_treatment_detail_visit_id` FOREIGN KEY (`visit_id`) REFERENCES `t_visit_record` (`visit_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_treatment_detail` ADD CONSTRAINT `fk_treatment_detail_treat_id` FOREIGN KEY (`treat_id`) REFERENCES `t_treatment_catalog` (`treat_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_invoice` ADD CONSTRAINT `fk_invoice_visit_id` FOREIGN KEY (`visit_id`) REFERENCES `t_visit_record` (`visit_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_invoice_line` ADD CONSTRAINT `fk_invoice_line_invoice_id` FOREIGN KEY (`invoice_id`) REFERENCES `t_invoice` (`invoice_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_invoice_line` ADD CONSTRAINT `fk_invoice_line_detail_id` FOREIGN KEY (`detail_id`) REFERENCES `t_treatment_detail` (`detail_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_quarter_performance` ADD CONSTRAINT `fk_quarter_performance_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `t_employee` (`employee_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_incentive` ADD CONSTRAINT `fk_incentive_perf_id` FOREIGN KEY (`perf_id`) REFERENCES `t_quarter_performance` (`perf_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_incentive` ADD CONSTRAINT `fk_incentive_operator_id` FOREIGN KEY (`operator_id`) REFERENCES `t_employee` (`employee_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_cost_record` ADD CONSTRAINT `fk_cost_record_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `t_employee` (`employee_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_cost_record` ADD CONSTRAINT `fk_cost_record_clinic_id` FOREIGN KEY (`clinic_id`) REFERENCES `t_clinic` (`clinic_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_cost_record` ADD CONSTRAINT `fk_cost_record_operator_id` FOREIGN KEY (`operator_id`) REFERENCES `t_employee` (`employee_id`) ON UPDATE CASCADE ON DELETE RESTRICT;
ALTER TABLE `t_operation_log` ADD CONSTRAINT `fk_operation_log_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `t_employee` (`employee_id`) ON UPDATE CASCADE ON DELETE RESTRICT;

-- 常用查询索引
CREATE INDEX `idx_appt_time` ON `t_appointment` (`appt_time`);
CREATE INDEX `idx_appt_clinic_time` ON `t_appointment` (`clinic_id`, `appt_time`);
CREATE INDEX `idx_visit_date` ON `t_visit_record` (`visit_date`);
CREATE INDEX `idx_cost_period` ON `t_cost_record` (`period`, `employee_id`);
CREATE INDEX `idx_log_time` ON `t_operation_log` (`op_time`);
