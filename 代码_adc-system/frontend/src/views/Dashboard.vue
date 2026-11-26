<template>
  <div>
    <el-row :gutter="14">
      <el-col :span="4" v-for="k in kpis" :key="k.key">
        <el-card shadow="hover">
          <div class="muted">{{ k.label }}</div>
          <div style="font-size:24px;font-weight:700;margin-top:6px;color:#1d2b36">
            {{ fmt(k.key, data?.[k.key]) }}
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="page-card" shadow="never">
      <template #header>今日预约（{{ today }}）</template>
      <el-table :data="todayAppts" size="small" v-loading="loading">
        <el-table-column prop="appt_id" label="预约号" width="90" />
        <el-table-column prop="appt_time" label="时间" width="160">
          <template #default="{ row }">{{ (row.appt_time || '').replace('T', ' ').slice(0, 16) }}</template>
        </el-table-column>
        <el-table-column prop="patient_name" label="患者" width="110" />
        <el-table-column prop="patient_phone" label="电话" width="130" />
        <el-table-column prop="doctor_name" label="牙医" width="110" />
        <el-table-column prop="clinic_id" label="诊所" width="90" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getDashboard, listAppointments } from '../api'
import { localToday } from '../date'

const today = localToday()
const data = ref(null)
const todayAppts = ref([])
const loading = ref(false)

const kpis = [
  { key: 'today_appts', label: '今日预约' },
  { key: 'today_visited', label: '今日到诊' },
  { key: 'patients', label: '患者总数' },
  { key: 'clinics', label: '营业诊所' },
  { key: 'dentists', label: '牙医人数' },
  { key: 'month_income', label: '本月收入 (¥)' },
]
const fmt = (k, v) => (k === 'month_income' ? Number(v || 0).toLocaleString() : (v ?? 0))
const statusMap = { pending: ['待到诊', 'primary'], visited: ['已到诊', 'success'], no_show: ['爽约', 'danger'], cancel: ['已取消', 'info'] }
const statusText = (s) => statusMap[s]?.[0] || s
const statusType = (s) => statusMap[s]?.[1] || 'info'

onMounted(async () => {
  loading.value = true
  try {
    data.value = await getDashboard()
    const r = await listAppointments({ date_from: today, date_to: today, size: 50 })
    todayAppts.value = r.items
  } finally { loading.value = false }
})
</script>
