<template>
  <div>
    <el-card shadow="never">
      <div class="toolbar">
        <el-date-picker v-model="range" type="daterange" value-format="YYYY-MM-DD"
                        start-placeholder="起始日期" end-placeholder="截止日期" style="width:260px" />
        <el-select v-model="clinicId" placeholder="全部诊所" clearable style="width:180px">
          <el-option v-for="c in clinics" :key="c.clinic_id" :value="c.clinic_id"
                     :label="`${c.clinic_id} ${c.post_address?.slice(0, 10)}`" />
        </el-select>
        <el-select v-model="doctorId" placeholder="全部牙医" clearable filterable style="width:170px">
          <el-option v-for="d in dentists" :key="d.employee_id" :value="d.employee_id"
                     :label="`${d.employee_id} ${d.name}`" />
        </el-select>
        <el-select v-model="status" placeholder="全部状态" clearable style="width:130px">
          <el-option value="pending" label="待到诊" /><el-option value="visited" label="已到诊" />
          <el-option value="no_show" label="爽约" /><el-option value="cancel" label="已取消" />
        </el-select>
        <el-input v-model="keyword" placeholder="患者名 / 电话 / 预约号" style="width:200px" clearable
                  @keyup.enter="load(1)" />
        <el-button type="primary" @click="load(1)">查询</el-button>
        <el-button v-if="hasMenu('appointment')" type="success" @click="openCreate">新建预约（UC1）</el-button>
      </div>

      <el-table :data="items" v-loading="loading" size="small">
        <el-table-column prop="appt_id" label="预约号" width="90" />
        <el-table-column label="预约时间" width="160">
          <template #default="{ row }">{{ (row.appt_time || '').replace('T', ' ').slice(0, 16) }}</template>
        </el-table-column>
        <el-table-column prop="patient_name" label="患者" width="100" />
        <el-table-column prop="patient_phone" label="患者电话" width="130" />
        <el-table-column prop="doctor_name" label="牙医" width="100" />
        <el-table-column prop="clinic_id" label="诊所" width="80" />
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag size="small" :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="cancel_reason" label="取消原因" min-width="120" />
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 'pending'">
              <el-button v-if="hasMenu('visit')" link type="success" @click="arrive(row)">到诊</el-button>
              <el-button v-if="hasMenu('appointment')" link type="warning" @click="noShow(row)">爽约</el-button>
              <el-button v-if="hasMenu('appointment')" link type="danger" @click="cancel(row)">取消</el-button>
            </template>
            <span v-else class="muted">-</span>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination style="margin-top:12px" layout="total, prev, pager, next" :total="total"
                     :page-size="size" :current-page="page" @current-change="load" />
    </el-card>

    <!-- 新建预约：选牙医 → 选日期 → 从排班时段中选（UC1 业务规则 4） -->
    <el-dialog v-model="dlg" title="新建预约（UC1）" width="640px">
      <el-alert type="info" :closable="false" style="margin-bottom:12px"
                title="预约时段必须落在该牙医的排班时段内，同一牙医同一时段不可重复占用（业务规则 4）" />
      <el-form label-width="90px">
        <el-form-item label="患者" required>
          <el-select v-model="form.patient_id" filterable remote :remote-method="searchPatient"
                     :loading="pSearching" placeholder="输入患者姓名 / 手机号检索" style="width:100%">
            <el-option v-for="p in patientOpts" :key="p.patient_id" :value="p.patient_id"
                       :label="`${p.patient_id} ${p.name} ${p.phone}`" />
          </el-select>
        </el-form-item>
        <el-form-item label="牙医" required>
          <el-select v-model="form.employee_id" filterable style="width:100%" @change="loadSlots">
            <el-option v-for="d in dentists" :key="d.employee_id" :value="d.employee_id"
                       :label="`${d.employee_id} ${d.name}`" />
          </el-select>
        </el-form-item>
        <el-form-item label="日期" required>
          <el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DD" @change="loadSlots" />
        </el-form-item>
        <el-form-item label="可约时段">
          <div v-if="slots.length" style="display:flex;flex-wrap:wrap;gap:8px">
            <el-tag v-for="s in slots" :key="s.schedule_id"
                    :type="pick === s.start_time ? 'success' : s.available ? 'info' : 'danger'"
                    style="cursor:pointer" @click="pickSlot(s)">
              {{ s.start_time.slice(0, 5) }} - {{ s.end_time.slice(0, 5) }}
              {{ s.available ? '' : '（已约）' }}
            </el-tag>
          </div>
          <span v-else class="muted">该牙医当日无排班（请先在系统管理中排班）</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dlg = false">取消</el-button>
        <el-button type="primary" :disabled="!canSubmit" :loading="saving" @click="save">确认预约</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox, ElNotification } from 'element-plus'
import { listAppointments, createAppointment, arriveAppointment, noShowAppointment,
         cancelAppointment, getSlots, getClinics, listDentists, listPatients } from '../api'
import { hasMenu } from '../store'
import { localToday } from '../date'

const today = localToday()
const range = ref([today, today])
const clinicId = ref(''), doctorId = ref(''), status = ref(''), keyword = ref('')
const items = ref([]), total = ref(0), page = ref(1), size = 20, loading = ref(false)
const clinics = ref([]), dentists = ref([])

const dlg = ref(false), saving = ref(false)
const form = ref({ patient_id: '', employee_id: '', date: today })
const slots = ref([]), pick = ref(''), pickedSchedule = ref('')
const patientOpts = ref([]), pSearching = ref(false)

const canSubmit = computed(() => form.value.patient_id && form.value.employee_id
  && form.value.date && pick.value)

const statusMap = { pending: ['待到诊', 'primary'], visited: ['已到诊', 'success'],
                    no_show: ['爽约', 'danger'], cancel: ['已取消', 'info'] }
const statusText = (s) => statusMap[s]?.[0] || s
const statusType = (s) => statusMap[s]?.[1] || 'info'

async function load(p = page.value) {
  page.value = p; loading.value = true
  try {
    const r = await listAppointments({
      date_from: range.value?.[0], date_to: range.value?.[1], clinic_id: clinicId.value,
      employee_id: doctorId.value, status: status.value, keyword: keyword.value, page: p, size,
    })
    items.value = r.items; total.value = r.total
  } finally { loading.value = false }
}

async function searchPatient(kw) {
  if (!kw) return
  pSearching.value = true
  try {
    const r = await listPatients({ keyword: kw, page: 1, size: 20 })
    patientOpts.value = r.items
  } finally { pSearching.value = false }
}

async function loadSlots() {
  pick.value = ''; pickedSchedule.value = ''; slots.value = []
  if (!form.value.employee_id || !form.value.date) return
  const r = await getSlots({ employee_id: form.value.employee_id, work_date: form.value.date })
  slots.value = r.slots
}
function pickSlot(s) {
  if (!s.available) { ElMessage.warning('该时段已被占用'); return }
  pick.value = s.start_time; pickedSchedule.value = s.schedule_id
}

async function openCreate() {
  form.value = { patient_id: '', employee_id: '', date: today }
  slots.value = []; pick.value = ''
  dlg.value = true
}
async function save() {
  saving.value = true
  try {
    const appt_time = `${form.value.date}T${pick.value.slice(0, 5)}:00`
    const r = await createAppointment({
      patient_id: form.value.patient_id, employee_id: form.value.employee_id,
      clinic_id: '', appt_time, schedule_id: pickedSchedule.value,
    })
    ElNotification.success({ title: '预约成功', message: `${r.appt_id} · ${r.msg}` })
    dlg.value = false; load(1)
  } finally { saving.value = false }
}

async function arrive(row) {
  const { value } = await ElMessageBox.prompt(`为 ${row.patient_name} 登记到诊，可填写主诉（生成就诊记录 UC3）`,
    '到诊登记', { inputPlaceholder: '主诉（可空）' })
  const r = await arriveAppointment(row.appt_id, value || '')
  ElNotification.success({ title: '到诊成功', message: `已生成就诊记录 ${r.visit_id}` })
  load()
}
async function noShow(row) {
  await ElMessageBox.confirm(`确认将 ${row.patient_name} 的预约登记为爽约？`, '爽约登记')
  await noShowAppointment(row.appt_id)
  ElMessage.success('已登记爽约'); load()
}
async function cancel(row) {
  const { value } = await ElMessageBox.prompt('取消原因必填（UC3 业务规则 2）', '取消预约', {
    inputValidator: (v) => (v && v.trim() ? true : '请填写取消原因'),
  })
  await cancelAppointment(row.appt_id, value.trim())
  ElMessage.success('已取消'); load()
}

onMounted(async () => {
  load(1)
  clinics.value = await getClinics()
  dentists.value = await listDentists()
  searchPatient('')
})
</script>
