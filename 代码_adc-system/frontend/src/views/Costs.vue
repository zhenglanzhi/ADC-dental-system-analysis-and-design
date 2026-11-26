<template>
  <el-tabs v-model="tab" type="border-card">
    <!-- 成本录入 UC14 -->
    <el-tab-pane label="成本录入（UC14）" name="cost">
      <div class="toolbar">
        <el-select v-model="fPeriod" placeholder="全部期间" clearable style="width:130px" @change="loadCosts">
          <el-option v-for="q in quarters" :key="q" :value="q" :label="q" />
        </el-select>
        <el-select v-model="fClinic" placeholder="全部诊所" clearable style="width:200px" @change="loadCosts">
          <el-option v-for="c in clinics" :key="c.clinic_id" :value="c.clinic_id"
                     :label="`${c.clinic_id} ${c.post_address?.slice(0, 12)}`" />
        </el-select>
        <el-select v-model="fType" placeholder="全部类型" clearable style="width:130px" @change="loadCosts">
          <el-option value="1" label="耗材成本" /><el-option value="2" label="运营成本" />
        </el-select>
        <el-button v-if="hasMenu('cost')" type="success" @click="dlg = true">录入成本</el-button>
      </div>
      <el-table :data="costs" v-loading="loading" size="small" show-summary sum-text="合计">
        <el-table-column prop="cost_id" label="成本号" width="90" />
        <el-table-column prop="period" label="期间" width="90" />
        <el-table-column prop="clinic_id" label="诊所" width="80" />
        <el-table-column prop="type_name" label="类型" width="100" />
        <el-table-column prop="scope" label="归属" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="row.scope === '诊所公共' ? 'warning' : 'primary'">{{ row.scope }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="employee_name" label="归属牙医" width="100">
          <template #default="{ row }">{{ row.employee_name || '-' }}</template>
        </el-table-column>
        <el-table-column prop="amount" label="金额 ¥" width="120">
          <template #default="{ row }">{{ Number(row.amount).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column prop="record_date" label="记录日期" width="110" />
        <el-table-column v-if="hasMenu('cost')" label="" width="70">
          <template #default="{ row }">
            <el-button link type="danger" @click="removeCost(row)">删</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-tab-pane>

    <!-- 激励发放 UC10 -->
    <el-tab-pane label="激励发放（UC10）" name="incentive">
      <div class="toolbar">
        <el-button v-if="hasMenu('cost')" type="primary" @click="openIncentive">登记发放</el-button>
        <span class="muted">分期累计发放不得超过该期应发激励（UC10 扩展 2a）</span>
      </div>
      <el-table :data="incentives" v-loading="incLoading" size="small">
        <el-table-column prop="incentive_id" label="激励号" width="100" />
        <el-table-column prop="employee_name" label="牙医" width="110" />
        <el-table-column prop="perf_id" label="业绩单" width="100" />
        <el-table-column prop="quarter" label="季度" width="90" />
        <el-table-column prop="bonus_fund" label="应发 ¥" width="110">
          <template #default="{ row }">{{ Number(row.bonus_fund).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column prop="amount" label="本次发放 ¥" width="120">
          <template #default="{ row }">{{ Number(row.amount).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column prop="pay_date" label="发放日期" width="110" />
        <el-table-column prop="status" label="状态" width="80">
          <template #default="{ row }"><el-tag size="small" type="success">{{ row.status === '1' ? '已发放' : row.status }}</el-tag></template>
        </el-table-column>
      </el-table>
    </el-tab-pane>

    <!-- 录入成本 -->
    <el-dialog v-model="dlg" title="录入一笔成本（UC14）" width="480px">
      <el-form :model="form" label-width="110px">
        <el-form-item label="成本类型" required>
          <el-radio-group v-model="form.cost_type">
            <el-radio value="1">耗材成本</el-radio><el-radio value="2">运营成本</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="归属" required>
          <el-radio-group v-model="isPublic">
            <el-radio :value="true">诊所公共（报表分摊）</el-radio>
            <el-radio :value="false">个人归属</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="!isPublic" label="归属牙医" required>
          <el-select v-model="form.employee_id" filterable style="width:100%">
            <el-option v-for="d in dentists" :key="d.employee_id" :value="d.employee_id"
                       :label="`${d.employee_id} ${d.name}`" />
          </el-select>
        </el-form-item>
        <el-form-item label="诊所" required>
          <el-select v-model="form.clinic_id" filterable style="width:100%">
            <el-option v-for="c in clinics" :key="c.clinic_id" :value="c.clinic_id"
                       :label="`${c.clinic_id} ${c.post_address?.slice(0, 14)}`" />
          </el-select>
        </el-form-item>
        <el-form-item label="期间" required>
          <el-select v-model="form.period" style="width:160px">
            <el-option v-for="q in quarters" :key="q" :value="q" :label="q" />
          </el-select>
        </el-form-item>
        <el-form-item label="金额 ¥" required>
          <el-input-number v-model="form.amount" :min="0.01" :precision="2" style="width:180px" />
        </el-form-item>
        <el-form-item label="记录日期">
          <el-date-picker v-model="form.record_date" type="date" value-format="YYYY-MM-DD" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dlg = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveCost">保存</el-button>
      </template>
    </el-dialog>

    <!-- 登记激励 -->
    <el-dialog v-model="incDlg" title="登记激励发放（UC10）" width="460px">
      <el-form label-width="110px">
        <el-form-item label="业绩单" required>
          <el-select v-model="incForm.perf_id" filterable style="width:100%" placeholder="选择业绩单">
            <el-option v-for="p in perfOpts" :key="p.perf_id" :value="p.perf_id"
                       :label="`${p.perf_id} ${p.doctor_name} ${p.quarter} 应发 ¥${p.bonus_fund}`" />
          </el-select>
        </el-form-item>
        <el-form-item label="本次金额 ¥" required>
          <el-input-number v-model="incForm.amount" :min="0.01" :precision="2" style="width:180px" />
        </el-form-item>
        <el-form-item label="发放日期">
          <el-date-picker v-model="incForm.pay_date" type="date" value-format="YYYY-MM-DD" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="incDlg = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveIncentive">确认发放</el-button>
      </template>
    </el-dialog>
  </el-tabs>
</template>

<script setup>
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listCosts, createCost, deleteCost, listIncentives, createIncentive,
         getClinics, listDentists, performanceList } from '../api'
import { hasMenu } from '../store'

const quarters = ['2026Q4', '2026Q3', '2026Q2', '2026Q1']
const tab = ref('cost')
const costs = ref([]), loading = ref(false)
const fPeriod = ref(''), fClinic = ref(''), fType = ref('')
const clinics = ref([]), dentists = ref([])
const incentives = ref([]), incLoading = ref(false)
const dlg = ref(false), incDlg = ref(false), saving = ref(false)
const isPublic = ref(true)
const form = reactive({ employee_id: '', clinic_id: '', cost_type: '1', period: '2026Q4', amount: 100, record_date: '' })
const incForm = reactive({ perf_id: '', amount: 100, pay_date: '' })
const perfOpts = ref([])

const loadCosts = async () => {
  loading.value = true
  try {
    const r = await listCosts({ period: fPeriod.value || undefined, clinic_id: fClinic.value || undefined,
                                cost_type: fType.value || undefined })
    costs.value = r.items
  } finally { loading.value = false }
}
const loadIncentives = async () => {
  incLoading.value = true
  try { incentives.value = await listIncentives() } finally { incLoading.value = false }
}

watch(dlg, (v) => { if (v) { isPublic.value = true; form.employee_id = '' } })
async function saveCost() {
  saving.value = true
  try {
    const r = await createCost({ ...form, employee_id: isPublic.value ? null : form.employee_id })
    ElMessage.success(`成本 ${r.cost_id} 已录入`)
    dlg.value = false; loadCosts()
  } finally { saving.value = false }
}
async function removeCost(row) {
  await ElMessageBox.confirm(`确认删除成本 ${row.cost_id}（¥${row.amount}）？删除后建议重算 ${row.period} 业绩`,
    '删除成本', { type: 'warning' })
  await deleteCost(row.cost_id)
  ElMessage.success('已删除'); loadCosts()
}

async function openIncentive() {
  incDlg.value = true
  const r = await performanceList(pCurrent())
  perfOpts.value = r.items
}
const pCurrent = () => (incentives.value[0]?.quarter) || '2026Q3'
async function saveIncentive() {
  saving.value = true
  try {
    const r = await createIncentive({ ...incForm })
    ElMessage.success(`已发放 ${r.incentive_id}，累计 ¥${r.paid_total}，剩余应发 ¥${r.remain}`)
    incDlg.value = false; loadIncentives()
  } finally { saving.value = false }
}

onMounted(() => {
  loadCosts(); loadIncentives()
  getClinics().then((c) => (clinics.value = c))
  listDentists().then((d) => (dentists.value = d))
})
</script>
