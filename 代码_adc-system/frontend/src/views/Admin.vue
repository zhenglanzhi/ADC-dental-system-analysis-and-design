<template>
  <el-tabs v-model="tab" type="border-card">
    <!-- 员工管理 UC12 -->
    <el-tab-pane label="员工管理" name="emp">
      <div class="toolbar">
        <el-input v-model="empKw" placeholder="姓名 / 工号 / 电话" style="width:200px" clearable @keyup.enter="loadEmps" />
        <el-button type="primary" @click="loadEmps">查询</el-button>
        <el-button type="success" @click="openNewEmp">新增员工</el-button>
      </div>
      <el-table :data="emps" v-loading="empLoading" size="small">
        <el-table-column prop="employee_id" label="工号" width="80" />
        <el-table-column prop="name" label="姓名" width="110" />
        <el-table-column prop="position" label="岗位" width="100" />
        <el-table-column prop="phone" label="电话" width="140" />
        <el-table-column prop="role_names" label="角色" min-width="120" />
        <el-table-column prop="qualifications" label="牙医资质" min-width="160" />
        <el-table-column prop="schedule_cnt" label="排班数" width="80" />
        <el-table-column label="操作" width="170" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEditEmp(row)">编辑</el-button>
            <el-button link type="primary" @click="openRoles(row)">角色</el-button>
            <el-button link type="primary" @click="openQuals(row)">资质</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-tab-pane>

    <!-- 排班管理 -->
    <el-tab-pane label="排班管理" name="sch">
      <div class="toolbar">
        <el-select v-model="schDoc" placeholder="全部牙医" clearable filterable style="width:170px" @change="loadSch">
          <el-option v-for="d in dentists" :key="d.employee_id" :value="d.employee_id"
                     :label="`${d.employee_id} ${d.name}`" />
        </el-select>
        <el-date-picker v-model="schRange" type="daterange" value-format="YYYY-MM-DD"
                        start-placeholder="起" end-placeholder="止" style="width:250px" @change="loadSch" />
        <el-button type="primary" @click="loadSch">查询</el-button>
        <el-button type="success" @click="addDlg = true">新增单条</el-button>
        <el-button type="warning" @click="genDlg = true">批量生成排班</el-button>
      </div>
      <el-table :data="schs" v-loading="schLoading" size="small" height="420">
        <el-table-column prop="schedule_id" label="排班号" width="90" />
        <el-table-column prop="work_date" label="日期" width="110" />
        <el-table-column label="时段" width="140">
          <template #default="{ row }">{{ row.start_time.slice(0, 5) }} - {{ row.end_time.slice(0, 5) }}</template>
        </el-table-column>
        <el-table-column prop="doctor_name" label="牙医" width="100" />
        <el-table-column prop="clinic_id" label="诊所" width="80" />
        <el-table-column prop="booked" label="已约" width="70" />
        <el-table-column label="操作" width="80">
          <template #default="{ row }">
            <el-button link type="danger" @click="removeSch(row)">删</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-tab-pane>

    <!-- 治疗项目目录 UC13 -->
    <el-tab-pane label="治疗项目目录" name="catalog">
      <div class="toolbar">
        <el-button type="success" @click="openNewTreat">新增治疗项目</el-button>
      </div>
      <el-table :data="treatments" size="small">
        <el-table-column prop="treat_id" label="编号" width="80" />
        <el-table-column prop="treat_code" label="代码" width="90" />
        <el-table-column prop="treat_name" label="项目名称" min-width="160" />
        <el-table-column prop="category" label="分类" width="130" />
        <el-table-column prop="std_unit_price" label="标准单价 ¥" width="110" />
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag size="small" :type="row.status === '1' ? 'success' : 'info'">
              {{ row.status === '1' ? '启用' : '停用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="130" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEditTreat(row)">编辑</el-button>
            <el-button link :type="row.status === '1' ? 'warning' : 'success'" @click="toggleTreat(row)">
              {{ row.status === '1' ? '停用' : '启用' }}</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-tab-pane>

    <!-- 角色权限 UC12 -->
    <el-tab-pane label="角色权限" name="role">
      <el-alert type="info" :closable="false" style="margin-bottom:12px"
                title="员工 → 角色 → 菜单：角色决定登录后可见菜单（UC12 用例）" />
      <el-table :data="roleMatrix" size="small">
        <el-table-column prop="role" label="角色" width="110" fixed />
        <el-table-column v-for="m in menus" :key="m.perm_code" :label="m.menu_name" align="center" width="90">
          <template #default="{ row }">
            <el-icon v-if="row.set.has(m.menu_id)" color="#67c23a"><CircleCheckFilled /></el-icon>
            <span v-else class="muted">—</span>
          </template>
        </el-table-column>
      </el-table>
    </el-tab-pane>

    <!-- 诊所 UC11 -->
    <el-tab-pane label="诊所列表" name="clinic">
      <div class="toolbar">
        <el-button type="success" @click="openNewClinic">新增诊所</el-button>
      </div>
      <el-table :data="clinics" size="small">
        <el-table-column prop="clinic_id" label="编号" width="80" />
        <el-table-column prop="post_address" label="地址" min-width="200" />
        <el-table-column prop="manager_name" label="店长" width="100" />
        <el-table-column prop="phone" label="电话" width="140" />
        <el-table-column prop="email" label="邮箱" min-width="150" />
        <el-table-column prop="office_area" label="面积(㎡)" width="90" />
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag size="small" :type="row.status === '1' ? 'success' : 'info'">
              {{ row.status === '1' ? '营业中' : '停业' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="130" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEditClinic(row)">编辑</el-button>
            <el-button link :type="row.status === '1' ? 'warning' : 'success'" @click="toggleClinic(row)">
              {{ row.status === '1' ? '停用' : '启用' }}</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-tab-pane>

    <!-- 新增/编辑员工 -->
    <el-dialog v-model="empDlg" :title="editEid ? `编辑 ${editEid}` : '新增员工（UC12）'" width="500px">
      <el-form :model="empForm" label-width="100px">
        <el-form-item label="姓名" required><el-input v-model="empForm.name" /></el-form-item>
        <el-form-item label="岗位" required>
          <el-select v-model="empForm.position" style="width:100%">
            <el-option v-for="p in ['CEO', '系统管理员', '财务', '前台客服', '牙医']" :key="p" :value="p" :label="p" />
          </el-select>
        </el-form-item>
        <el-form-item label="电话" required><el-input v-model="empForm.phone" /></el-form-item>
        <el-form-item label="出生日期">
          <el-date-picker v-model="empForm.birth_date" type="date" value-format="YYYY-MM-DD" />
        </el-form-item>
        <el-form-item label="家庭住址"><el-input v-model="empForm.home_address" /></el-form-item>
        <el-form-item label="邮箱"><el-input v-model="empForm.email" /></el-form-item>
        <el-form-item v-if="!editEid" label="初始角色">
          <el-select v-model="empForm.role_ids" multiple style="width:100%">
            <el-option v-for="r in roles" :key="r.role_id" :value="r.role_id" :label="r.role_name" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="!editEid" label="牙医资质">
          <el-select v-model="empForm.qual_ids" multiple style="width:100%">
            <el-option v-for="q in quals" :key="q.qual_id" :value="q.qual_id" :label="q.qual_name" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="empDlg = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveEmp">保存</el-button>
      </template>
    </el-dialog>

    <!-- 角色 / 资质覆盖设置 -->
    <el-dialog v-model="assignDlg" :title="assignTitle" width="420px">
      <el-select v-model="assignIds" multiple style="width:100%">
        <el-option v-for="x in assignOpts" :key="x.id" :value="x.id" :label="x.name" />
      </el-select>
      <template #footer>
        <el-button @click="assignDlg = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveAssign">保存（覆盖式）</el-button>
      </template>
    </el-dialog>

    <!-- 新增单条排班 -->
    <el-dialog v-model="addDlg" title="新增单条排班" width="460px">
      <el-form label-width="90px">
        <el-form-item label="牙医" required>
          <el-select v-model="schForm.employee_id" filterable style="width:100%">
            <el-option v-for="d in dentists" :key="d.employee_id" :value="d.employee_id"
                       :label="`${d.employee_id} ${d.name}`" />
          </el-select>
        </el-form-item>
        <el-form-item label="诊所" required>
          <el-select v-model="schForm.clinic_id" style="width:100%">
            <el-option v-for="c in clinics" :key="c.clinic_id" :value="c.clinic_id"
                       :label="`${c.clinic_id} ${c.post_address?.slice(0, 12)}`" />
          </el-select>
        </el-form-item>
        <el-form-item label="日期" required>
          <el-date-picker v-model="schForm.work_date" type="date" value-format="YYYY-MM-DD" />
        </el-form-item>
        <el-form-item label="时段" required>
          <el-time-picker v-model="schForm.start" format="HH:mm" placeholder="开始 HH:mm" style="width:130px" />
          <el-time-picker v-model="schForm.end" format="HH:mm" placeholder="结束 HH:mm" style="width:130px" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addDlg = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveSch">保存</el-button>
      </template>
    </el-dialog>

    <!-- 批量生成 -->
    <el-dialog v-model="genDlg" title="批量生成排班（按周几 + 时段）" width="560px">
      <el-form label-width="110px">
        <el-form-item label="牙医" required>
          <el-select v-model="genForm.employee_ids" multiple filterable style="width:100%">
            <el-option v-for="d in dentists" :key="d.employee_id" :value="d.employee_id"
                       :label="`${d.employee_id} ${d.name}`" />
          </el-select>
        </el-form-item>
        <el-form-item label="诊所" required>
          <el-select v-model="genForm.clinic_id" style="width:100%">
            <el-option v-for="c in clinics" :key="c.clinic_id" :value="c.clinic_id"
                       :label="`${c.clinic_id} ${c.post_address?.slice(0, 12)}`" />
          </el-select>
        </el-form-item>
        <el-form-item label="日期范围" required>
          <el-date-picker v-model="genRange" type="daterange" value-format="YYYY-MM-DD"
                          start-placeholder="起" end-placeholder="止" />
        </el-form-item>
        <el-form-item label="周几出诊">
          <el-checkbox-group v-model="genForm.weekdays">
            <el-checkbox v-for="(n, i) in ['周一', '周二', '周三', '周四', '周五', '周六', '周日']"
                         :key="i" :value="i">{{ n }}</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-form-item label="时段模板">
          <el-checkbox-group v-model="genSlots">
            <el-checkbox value="09:00-12:00">09:00-12:00</el-checkbox>
            <el-checkbox value="14:00-17:00">14:00-17:00</el-checkbox>
            <el-checkbox value="18:00-20:00">18:00-20:00</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="genDlg = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveGen">生成</el-button>
      </template>
    </el-dialog>

    <!-- 新增/编辑诊所 UC11 -->
    <el-dialog v-model="cliDlg" :title="cliEditId ? `编辑诊所 ${cliEditId}` : '新增诊所（UC11）'" width="500px">
      <el-form :model="cliForm" label-width="110px">
        <el-form-item label="诊所编号" required>
          <el-input v-model="cliForm.clinic_id" :disabled="!!cliEditId" placeholder="如 C016" />
        </el-form-item>
        <el-form-item label="邮政地址" required><el-input v-model="cliForm.post_address" /></el-form-item>
        <el-form-item label="主管姓名" required><el-input v-model="cliForm.manager_name" /></el-form-item>
        <el-form-item label="电话" required><el-input v-model="cliForm.phone" /></el-form-item>
        <el-form-item label="电子邮箱"><el-input v-model="cliForm.email" /></el-form-item>
        <el-form-item label="办公面积(㎡)" required>
          <el-input-number v-model="cliForm.office_area" :min="1" :precision="2" style="width:100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="cliDlg = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveClinic">保存</el-button>
      </template>
    </el-dialog>

    <!-- 新增/编辑治疗项目 UC13 -->
    <el-dialog v-model="treatDlg" :title="treatEditId ? `编辑治疗项目 ${treatEditId}` : '新增治疗项目（UC13）'" width="480px">
      <el-form :model="treatForm" label-width="110px">
        <el-form-item label="治疗编码" required>
          <el-input v-model="treatForm.treat_code" placeholder="如 HYG001，编码唯一" />
        </el-form-item>
        <el-form-item label="项目名称" required><el-input v-model="treatForm.treat_name" /></el-form-item>
        <el-form-item label="分类" required>
          <el-select v-model="treatForm.category" filterable allow-create style="width:100%">
            <el-option v-for="c in ['预防', '修复', '外科', '影像', '正畸', '种植']" :key="c" :value="c" :label="c" />
          </el-select>
        </el-form-item>
        <el-form-item label="标准单价 ¥" required>
          <el-input-number v-model="treatForm.std_unit_price" :min="0.01" :precision="2" style="width:100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="treatDlg = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveTreat">保存</el-button>
      </template>
    </el-dialog>
  </el-tabs>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listEmployees, createEmployee, updateEmployee, setEmployeeRoles, setEmployeeQuals,
         listDentists, listSchedules, createSchedule, generateSchedules, deleteSchedule,
         getEmployee, getTreatments, getRoles, getMenus, getQualifications, getClinics,
         createClinic, updateClinic, setClinicStatus, createTreatment, updateTreatment, setTreatmentStatus } from '../api'
import { localToday } from '../date'

const tab = ref('emp')
const saving = ref(false)
const dentists = ref([]), clinics = ref([]), roles = ref([]), quals = ref([]), menus = ref([])

/* ---- 员工 ---- */
const emps = ref([]), empLoading = ref(false), empKw = ref('')
const empDlg = ref(false), editEid = ref('')
const empForm = reactive({ name: '', position: '牙医', phone: '', birth_date: '', home_address: '', email: '', role_ids: [], qual_ids: [] })
const loadEmps = async () => {
  empLoading.value = true
  try { emps.value = (await listEmployees({ keyword: empKw.value })).items } finally { empLoading.value = false }
}
function openNewEmp() {
  editEid.value = ''
  Object.assign(empForm, { name: '', position: '牙医', phone: '', birth_date: '', home_address: '', email: '', role_ids: [], qual_ids: [] })
  empDlg.value = true
}
async function openEditEmp(row) {
  editEid.value = row.employee_id
  const d = await getEmployee(row.employee_id)
  Object.assign(empForm, d.employee, { role_ids: [], qual_ids: [] })
  empDlg.value = true
}
async function saveEmp() {
  saving.value = true
  try {
    if (editEid.value) { await updateEmployee(editEid.value, empForm); ElMessage.success('已保存') }
    else {
      const r = await createEmployee(empForm)
      ElMessage.success(`员工 ${r.employee_id} 已新增（重登录后菜单生效）`)
    }
    empDlg.value = false; loadEmps()
  } finally { saving.value = false }
}

/* ---- 角色 / 资质覆盖 ---- */
const assignDlg = ref(false), assignIds = ref([]), assignOpts = ref([]), assignEid = ref(''), assignKind = ref('role')
const assignTitle = computed(() => assignKind.value === 'role' ? `设置角色（${assignEid.value}）` : `设置牙医资质（${assignEid.value}）`)
function openRoles(row) {
  assignKind.value = 'role'; assignEid.value = row.employee_id
  assignOpts.value = roles.value.map((r) => ({ id: r.role_id, name: r.role_name }))
  assignIds.value = (row.role_names || '').split(',').filter(Boolean)
    .map((n) => roles.value.find((r) => r.role_name === n)?.role_id).filter(Boolean)
  assignDlg.value = true
}
function openQuals(row) {
  assignKind.value = 'qual'; assignEid.value = row.employee_id
  assignOpts.value = quals.value.map((q) => ({ id: q.qual_id, name: q.qual_name }))
  const names = (row.qualifications || '').match(/^[^(（]+/gm) || []
  assignIds.value = names.map((n) => quals.value.find((q) => q.qual_name === n.trim())?.qual_id).filter(Boolean)
  assignDlg.value = true
}
async function saveAssign() {
  saving.value = true
  try {
    if (assignKind.value === 'role') { const r = await setEmployeeRoles(assignEid.value, assignIds.value); ElMessage.success(r.msg) }
    else { const r = await setEmployeeQuals(assignEid.value, assignIds.value); ElMessage.success(r.msg) }
    assignDlg.value = false; loadEmps()
  } finally { saving.value = false }
}

/* ---- 排班 ---- */
const schs = ref([]), schLoading = ref(false), schDoc = ref('')
const schRange = ref([localToday()])
const addDlg = ref(false), genDlg = ref(false)
const schForm = reactive({ employee_id: '', clinic_id: '', work_date: '', start: null, end: null })
const genForm = reactive({ employee_ids: [], clinic_id: '', weekdays: [0, 2, 4] })
const genRange = ref([]), genSlots = ref(['09:00-12:00', '14:00-17:00'])

const loadSch = async () => {
  schLoading.value = true
  try {
    const r = await listSchedules({ employee_id: schDoc.value || undefined,
      date_from: schRange.value?.[0], date_to: schRange.value?.[1] })
    schs.value = r.items
  } finally { schLoading.value = false }
}
async function saveSch() {
  saving.value = true
  try {
    const f = (d) => (d instanceof Date ? `${d.getHours().toString().padStart(2, '0')}:${d.getMinutes().toString().padStart(2, '0')}` : d)
    const r = await createSchedule({ ...schForm, start: f(schForm.start), end: f(schForm.end) })
    ElMessage.success(r.msg); addDlg.value = false; loadSch()
  } finally { saving.value = false }
}
async function saveGen() {
  if (!genRange.value?.length) { ElMessage.warning('请选择日期范围'); return }
  saving.value = true
  try {
    const r = await generateSchedules({
      ...genForm, date_from: genRange.value[0], date_to: genRange.value[1],
      slots: genSlots.value.map((s) => ({ start: s.split('-')[0], end: s.split('-')[1] })),
    })
    ElMessage.success(`生成 ${r.created} 条，跳过重叠 ${r.skipped_overlap} 条`)
    genDlg.value = false; loadSch()
  } finally { saving.value = false }
}
async function removeSch(row) {
  await ElMessageBox.confirm(`删除排班 ${row.schedule_id}（${row.work_date} ${row.doctor_name}）？`, '删除', { type: 'warning' })
  await deleteSchedule(row.schedule_id)
  ElMessage.success('已删除'); loadSch()
}

/* ---- 角色-菜单矩阵 ---- */
const roleMenus = ref([])
const roleMatrix = computed(() => {
  if (!menus.value.length || !roleMenus.value.length) return []
  return roles.value.map((r) => ({
    role: r.role_name,
    set: new Set(roleMenus.value.filter((x) => x.role_id === r.role_id).map((x) => x.menu_id)),
  }))
})
const rmMap = { R01: '*', R02: ['M01', 'M02', 'M03', 'M04', 'M05'], R03: ['M01', 'M02', 'M04', 'M05', 'M06'],
                R04: ['M01', 'M06', 'M11'], R05: ['M01', 'M05', 'M06', 'M10'] }
const treatments = ref([])

/* ---- UC11 诊所主数据维护 ---- */
const cliDlg = ref(false), cliEditId = ref('')
const cliForm = reactive({ clinic_id: '', post_address: '', manager_name: '', phone: '', email: '', office_area: 100 })
function openNewClinic() {
  cliEditId.value = ''
  Object.assign(cliForm, { clinic_id: '', post_address: '', manager_name: '', phone: '', email: '', office_area: 100 })
  cliDlg.value = true
}
function openEditClinic(row) {
  cliEditId.value = row.clinic_id
  Object.assign(cliForm, { clinic_id: row.clinic_id, post_address: row.post_address,
    manager_name: row.manager_name, phone: row.phone, email: row.email, office_area: row.office_area })
  cliDlg.value = true
}
async function saveClinic() {
  saving.value = true
  try {
    const r = cliEditId.value ? await updateClinic(cliEditId.value, cliForm) : await createClinic(cliForm)
    ElMessage.success(r.msg || '已保存')
    cliDlg.value = false
    clinics.value = await getClinics()
  } finally { saving.value = false }
}
async function toggleClinic(row) {
  const s = row.status === '1' ? '0' : '1'
  await ElMessageBox.confirm(
    `${s === '0' ? '停用' : '启用'}诊所 ${row.clinic_id}（${row.post_address?.slice(0, 16)}）？`, '诊所状态', { type: 'warning' })
  const r = await setClinicStatus(row.clinic_id, s)
  ElMessage.success(r.msg); clinics.value = await getClinics()
}

/* ---- UC13 治疗项目目录维护 ---- */
const treatDlg = ref(false), treatEditId = ref('')
const treatForm = reactive({ treat_code: '', treat_name: '', category: '预防', std_unit_price: 100 })
function openNewTreat() {
  treatEditId.value = ''
  Object.assign(treatForm, { treat_code: '', treat_name: '', category: '预防', std_unit_price: 100 })
  treatDlg.value = true
}
function openEditTreat(row) {
  treatEditId.value = row.treat_id
  Object.assign(treatForm, { treat_code: row.treat_code, treat_name: row.treat_name,
    category: row.category, std_unit_price: row.std_unit_price })
  treatDlg.value = true
}
async function saveTreat() {
  saving.value = true
  try {
    const r = treatEditId.value ? await updateTreatment(treatEditId.value, treatForm) : await createTreatment(treatForm)
    ElMessage.success(r.msg || '已保存')
    treatDlg.value = false
    treatments.value = await getTreatments()
  } finally { saving.value = false }
}
async function toggleTreat(row) {
  const s = row.status === '1' ? '0' : '1'
  await ElMessageBox.confirm(
    `${s === '0' ? '停用' : '启用'}治疗项目 ${row.treat_code}（${row.treat_name}）？已引用项目不可删除，仅可停用。`,
    '治疗项目状态', { type: 'warning' })
  const r = await setTreatmentStatus(row.treat_id, s)
  ElMessage.success(r.msg); treatments.value = await getTreatments()
}

onMounted(async () => {
  loadEmps(); loadSch()
  dentists.value = await listDentists()
  clinics.value = await getClinics()
  roles.value = await getRoles()
  menus.value = await getMenus()
  quals.value = await getQualifications()
  treatments.value = await getTreatments()
  roleMenus.value = menus.value.flatMap((m) =>
    Object.entries(rmMap).flatMap(([rid, ms]) =>
      (ms === '*' || ms.includes(m.menu_id)) ? [{ role_id: rid, menu_id: m.menu_id }] : []))
})
</script>
