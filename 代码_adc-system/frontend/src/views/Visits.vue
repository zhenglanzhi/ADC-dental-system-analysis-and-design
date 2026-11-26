<template>
  <div>
    <el-card shadow="never">
      <div class="toolbar">
        <el-date-picker v-model="range" type="daterange" value-format="YYYY-MM-DD"
                        start-placeholder="就诊日期起" end-placeholder="就诊日期止" style="width:260px" />
        <el-input v-model="keyword" placeholder="患者姓名 / 就诊号" style="width:200px" clearable
                  @keyup.enter="load(1)" />
        <el-button type="primary" @click="load(1)">查询</el-button>
      </div>
      <el-table :data="items" v-loading="loading" size="small">
        <el-table-column prop="visit_id" label="就诊号" width="90" />
        <el-table-column prop="visit_date" label="就诊日期" width="110" />
        <el-table-column prop="patient_name" label="患者" width="100" />
        <el-table-column prop="patient_id" label="患者编号" width="100" />
        <el-table-column prop="doctor_name" label="牙医" width="100" />
        <el-table-column prop="problem_note" label="主诉" min-width="140" show-overflow-tooltip />
        <el-table-column prop="detail_cnt" label="明细数" width="70" />
        <el-table-column label="金额合计" width="110">
          <template #default="{ row }">¥ {{ row.total_amount ?? '-' }}</template>
        </el-table-column>
        <el-table-column label="结算单" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.invoice_id" size="small" type="success">{{ row.invoice_id }}</el-tag>
            <span v-else class="muted">未开票</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination style="margin-top:12px" layout="total, prev, pager, next" :total="total"
                     :page-size="size" :current-page="page" @current-change="load" />
    </el-card>

    <el-drawer v-model="drawer" :title="`就诊详情 ${vid}`" size="620px">
      <template v-if="detail">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="患者">{{ detail.visit.patient_name }}</el-descriptions-item>
          <el-descriptions-item label="牙医">{{ detail.visit.doctor_name }}</el-descriptions-item>
          <el-descriptions-item label="就诊日期">{{ detail.visit.visit_date }}</el-descriptions-item>
          <el-descriptions-item label="诊所">{{ detail.visit.clinic_id }}</el-descriptions-item>
          <el-descriptions-item label="主诉" :span="2">{{ detail.visit.problem_note || '-' }}</el-descriptions-item>
        </el-descriptions>

        <h4>治疗明细（UC4：金额 = 数量 × 标准单价）合计 ¥{{ detail.detail_total }}</h4>
        <el-table :data="detail.details" size="small">
          <el-table-column prop="detail_id" label="明细号" width="80" />
          <el-table-column prop="treat_name" label="项目" min-width="120" />
          <el-table-column prop="std_unit_qty" label="数量" width="60" />
          <el-table-column prop="std_unit_price" label="单价" width="80" />
          <el-table-column prop="amount" label="金额" width="80" />
          <el-table-column v-if="hasMenu('visit')" label="" width="60">
            <template #default="{ row }">
              <el-button v-if="!detail.invoice" link type="danger" size="small"
                         @click="removeDetail(row)">删</el-button>
            </template>
          </el-table-column>
        </el-table>

        <div v-if="hasMenu('visit') && !detail.invoice" style="margin-top:10px">
          <el-space wrap>
            <el-select v-model="newDetail.treat_id" filterable placeholder="选择治疗项目（UC13 目录）"
                       style="width:260px">
              <el-option v-for="t in treatments" :key="t.treat_id" :value="t.treat_id"
                         :label="`${t.treat_id} ${t.treat_name} ¥${t.std_unit_price}`" />
            </el-select>
            <el-input-number v-model="newDetail.qty" :min="0.1" :step="0.5" style="width:120px" />
            <el-button type="success" @click="addOneDetail">添加明细</el-button>
          </el-space>
        </div>

        <el-divider />
        <template v-if="detail.invoice">
          <h4>结算单 {{ detail.invoice.invoice_id }}（UC5：就诊 1 : 1 结算单）
            总额 ¥{{ detail.invoice.total_price }}</h4>
          <el-button size="small" @click="loadInvoice">查看行项目</el-button>
          <el-table v-if="invLines.length" :data="invLines" size="small" style="margin-top:8px">
            <el-table-column prop="line_no" label="行" width="50" />
            <el-table-column prop="treat_name" label="项目" min-width="140" />
            <el-table-column prop="unit_qty" label="数量" width="60" />
            <el-table-column prop="unit_price" label="单价" width="80" />
            <el-table-column prop="subtotal" label="小计" width="80" />
          </el-table>
          <el-alert v-if="invCheck !== null" :type="invCheck ? 'success' : 'error'" :closable="false"
                    style="margin-top:8px"
                    :title="invCheck ? '行项目小计之和 = 结算单总额，校验通过' : '行项目与总额不一致！'" />
        </template>
        <el-button v-else-if="hasMenu('invoice')" type="primary"
                   :disabled="!detail.details.length" @click="makeInvoice">
          开具结算单（UC5）
        </el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElNotification } from 'element-plus'
import { listVisits, getVisit, addDetail, deleteDetail, createInvoice, getInvoice, getTreatments } from '../api'
import { hasMenu } from '../store'

const range = ref([]), keyword = ref('')
const items = ref([]), total = ref(0), page = ref(1), size = 20, loading = ref(false)
const drawer = ref(false), detail = ref(null), vid = ref('')
const treatments = ref([]), invLines = ref([]), invCheck = ref(null)
const newDetail = reactive({ treat_id: '', qty: 1 })

async function load(p = page.value) {
  page.value = p; loading.value = true
  try {
    const r = await listVisits({ date_from: range.value?.[0], date_to: range.value?.[1],
                                 keyword: keyword.value, page: p, size })
    items.value = r.items; total.value = r.total
  } finally { loading.value = false }
}

async function openDetail(row) {
  vid.value = row.visit_id
  invLines.value = []; invCheck.value = null
  drawer.value = true
  await refresh()
  if (detail.value.invoice) loadInvoice()
}
async function refresh() { detail.value = await getVisit(vid.value) }

async function addOneDetail() {
  if (!newDetail.treat_id) { ElMessage.warning('请选择治疗项目'); return }
  await addDetail(vid.value, { treat_id: newDetail.treat_id, qty: newDetail.qty })
  ElMessage.success('已记录'); await refresh()
}
async function removeDetail(row) {
  await deleteDetail(vid.value, row.detail_id)
  ElMessage.success('已删除'); await refresh()
}
async function makeInvoice() {
  const r = await createInvoice(vid.value)
  ElNotification.success({ title: '开票成功', message: `${r.invoice_id} 总额 ¥${r.total_price}，共 ${r.lines} 行` })
  await refresh(); loadInvoice()
}
async function loadInvoice() {
  const r = await getInvoice(vid.value)
  invLines.value = r.lines; invCheck.value = r.check
}

onMounted(() => { load(1); getTreatments().then((t) => (treatments.value = t)) })
</script>
