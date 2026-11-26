<template>
  <el-tabs v-model="tab" type="border-card">
    <!-- 取消率：愿景度量口径 -->
    <el-tab-pane label="取消率报表（愿景度量）" name="cancel">
      <div class="toolbar">
        <el-select v-model="cQuarter" style="width:140px" @change="loadCancel">
          <el-option v-for="q in quarters" :key="q" :value="q" :label="q" />
        </el-select>
        <el-select v-model="cClinic" placeholder="全部诊所" clearable style="width:200px" @change="loadCancel">
          <el-option v-for="c in clinics" :key="c.clinic_id" :value="c.clinic_id"
                     :label="`${c.clinic_id} ${c.post_address?.slice(0, 12)}`" />
        </el-select>
        <span class="muted">口径：{{ cancelData?.formula }}</span>
      </div>
      <el-row :gutter="14" v-if="cancelData?.overall">
        <el-col :span="5"><el-card shadow="hover"><div class="muted">预约总数</div>
          <b style="font-size:22px">{{ cancelData.overall.total }}</b></el-card></el-col>
        <el-col :span="5"><el-card shadow="hover"><div class="muted">爽约</div>
          <b style="font-size:22px">{{ cancelData.overall.no_show }}</b></el-card></el-col>
        <el-col :span="5"><el-card shadow="hover"><div class="muted">取消</div>
          <b style="font-size:22px">{{ cancelData.overall.cancel }}</b></el-card></el-col>
        <el-col :span="5"><el-card shadow="hover"><div class="muted">取消率</div>
          <b style="font-size:22px;color:#e64545">{{ cancelData.overall.rate }}%</b></el-card></el-col>
        <el-col :span="4"><el-card shadow="hover"><div class="muted">愿景目标</div>
          <b style="font-size:16px">降低 30% 以上</b></el-card></el-col>
      </el-row>

      <h4>按月趋势</h4>
      <el-table :data="cancelData?.by_month || []" size="small">
        <el-table-column prop="month" label="月份" width="110" />
        <el-table-column prop="total" label="预约总数" width="100" />
        <el-table-column prop="no_show" label="爽约" width="80" />
        <el-table-column prop="cancel" label="取消" width="80" />
        <el-table-column label="取消率" min-width="260">
          <template #default="{ row }">
            <el-progress :percentage="Number(row.rate) || 0" :stroke-width="14"
                         :color="Number(row.rate) > 20 ? '#e64545' : '#67c23a'" />
          </template>
        </el-table-column>
      </el-table>

      <h4>按诊所</h4>
      <el-table :data="cancelData?.by_clinic || []" size="small">
        <el-table-column prop="clinic_id" label="诊所" width="90" />
        <el-table-column prop="post_address" label="地址" min-width="180" />
        <el-table-column prop="total" label="总数" width="80" />
        <el-table-column prop="no_show" label="爽约" width="70" />
        <el-table-column prop="cancel" label="取消" width="70" />
        <el-table-column prop="rate" label="取消率 %">
          <template #default="{ row }">
            <span :style="{ color: Number(row.rate) > 20 ? '#e64545' : '#67c23a', fontWeight: 700 }">
              {{ row.rate }}%</span>
          </template>
        </el-table-column>
      </el-table>
    </el-tab-pane>

    <!-- 季度业绩 UC9 -->
    <el-tab-pane label="季度业绩（UC9）" name="perf">
      <div class="toolbar">
        <el-select v-model="pQuarter" style="width:140px" @change="loadPerf">
          <el-option v-for="q in quarters" :key="q" :value="q" :label="q" />
        </el-select>
        <el-button v-if="hasMenu('report')" type="primary" :loading="generating"
                   @click="regenerate">重算本季业绩（含公共成本分摊）</el-button>
        <span class="muted" v-if="perfData">
          季度总收入 ¥{{ perfData.total_income?.toLocaleString() }} ·
          净利合计 ¥{{ perfData.total_profit?.toLocaleString() }}
        </span>
      </div>
      <el-table :data="perfData?.items || []" v-loading="perfLoading" size="small" show-summary>
        <el-table-column prop="employee_id" label="工号" width="80" />
        <el-table-column prop="doctor_name" label="牙医" width="110" />
        <el-table-column prop="income" label="收入 ¥" width="120">
          <template #default="{ row }">{{ Number(row.income).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column prop="supply_cost" label="耗材成本 ¥" width="120">
          <template #default="{ row }">{{ Number(row.supply_cost).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column prop="opex_cost" label="运营成本 ¥" width="120">
          <template #default="{ row }">{{ Number(row.opex_cost).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column prop="net_profit" label="净利 ¥" width="120">
          <template #default="{ row }">{{ Number(row.net_profit).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column prop="bonus_fund" label="激励基金 ¥" width="120">
          <template #default="{ row }">{{ Number(row.bonus_fund).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column label="审批状态" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ row.approve_status === '1' ? '已审批' : '待审批' }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-tab-pane>

    <!-- 排班占用率：人力利用率 -->
    <el-tab-pane label="排班占用率（人力利用率）" name="usage">
      <div class="toolbar">
        <el-select v-model="uQuarter" style="width:140px" @change="loadUsage">
          <el-option v-for="q in quarters" :key="q" :value="q" :label="q" />
        </el-select>
        <span class="muted">口径：{{ usageData?.definition }}</span>
      </div>
      <el-table :data="usageData?.items || []" size="small">
        <el-table-column prop="employee_id" label="工号" width="80" />
        <el-table-column prop="doctor_name" label="牙医" width="110" />
        <el-table-column prop="slot_cnt" label="排班时段数" width="110" />
        <el-table-column prop="used_cnt" label="已占用" width="90" />
        <el-table-column label="占用率" min-width="260">
          <template #default="{ row }">
            <el-progress :percentage="Number(row.usage_rate) || 0" :stroke-width="14"
                         :color="Number(row.usage_rate) > 50 ? '#67c23a' : '#e6a23c'" />
          </template>
        </el-table-column>
      </el-table>
    </el-tab-pane>
  </el-tabs>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElNotification } from 'element-plus'
import { cancellationRate, performanceList, generatePerformance, scheduleUsage, getClinics } from '../api'
import { hasMenu } from '../store'

const quarters = ['2026Q3', '2026Q4', '2026Q2', '2026Q1']
const tab = ref('cancel')
const cQuarter = ref('2026Q3'), cClinic = ref(''), cancelData = ref(null)
const pQuarter = ref('2026Q3'), perfData = ref(null), perfLoading = ref(false), generating = ref(false)
const uQuarter = ref('2026Q3'), usageData = ref(null)
const clinics = ref([])

const loadCancel = async () => { cancelData.value = await cancellationRate({ quarter: cQuarter.value, clinic_id: cClinic.value || undefined }) }
const loadPerf = async () => { perfLoading.value = true; try { perfData.value = await performanceList(pQuarter.value) } finally { perfLoading.value = false } }
const loadUsage = async () => { usageData.value = await scheduleUsage(uQuarter.value) }

async function regenerate() {
  generating.value = true
  try {
    const r = await generatePerformance(pQuarter.value)
    ElNotification.success({
      title: '业绩重算完成',
      message: `${r.count} 名牙医 · 公共成本 ¥${Number(r.public_cost_total).toLocaleString()} · ${r.allocation_rule}`,
    })
    loadPerf()
  } finally { generating.value = false }
}

onMounted(async () => {
  loadCancel(); loadPerf(); loadUsage()
  clinics.value = await getClinics()
})
</script>
