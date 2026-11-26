<template>
  <div>
    <el-card shadow="never">
      <div class="toolbar">
        <el-input v-model="keyword" placeholder="姓名 / 手机号 / 患者编号" style="width:240px" clearable
                  @keyup.enter="load(1)" />
        <el-button type="primary" @click="load(1)">查询</el-button>
        <el-button v-if="hasMenu('patient')" type="success" @click="openCreate">新建患者档案（UC2）</el-button>
        <span class="muted">共 {{ total }} 人</span>
      </div>
      <el-table :data="items" v-loading="loading" size="small">
        <el-table-column prop="patient_id" label="患者编号" width="100" />
        <el-table-column prop="name" label="姓名" width="110" />
        <el-table-column prop="phone" label="手机号" width="140" />
        <el-table-column prop="birth_date" label="出生日期" width="110" />
        <el-table-column prop="email" label="邮箱" min-width="150" />
        <el-table-column prop="allergy_cnt" label="过敏史" width="80">
          <template #default="{ row }">
            <el-tag size="small" :type="row.allergy_cnt ? 'danger' : 'info'">{{ row.allergy_cnt }} 项</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openDetail(row)">详情</el-button>
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination style="margin-top:12px" layout="total, prev, pager, next" :total="total"
                     :page-size="size" :current-page="page" @current-change="load" />
    </el-card>

    <!-- 新建 / 编辑 -->
    <el-dialog v-model="dlg" :title="editId ? `编辑患者 ${editId}` : '新建患者档案（UC2）'" width="520px">
      <el-form :model="form" label-width="110px">
        <el-form-item label="姓名" required><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="手机号" required><el-input v-model="form.phone" /></el-form-item>
        <el-form-item label="出生日期">
          <el-date-picker v-model="form.birth_date" type="date" value-format="YYYY-MM-DD" />
        </el-form-item>
        <el-form-item label="账单地址"><el-input v-model="form.bill_address" /></el-form-item>
        <el-form-item label="邮箱"><el-input v-model="form.email" /></el-form-item>
        <el-form-item label="紧急联系人"><el-input v-model="form.emerg_contact_name" /></el-form-item>
        <el-form-item label="紧急联系电话"><el-input v-model="form.emerg_contact_phone" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dlg = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <!-- 详情：过敏史 + 最近预约 -->
    <el-drawer v-model="drawer" :title="`患者详情 ${detailId}`" size="480px">
      <template v-if="detail">
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item v-for="f in [['name','姓名'],['phone','手机号'],['birth_date','出生日期'],
            ['email','邮箱'],['bill_address','账单地址'],['emerg_contact_name','紧急联系人'],
            ['emerg_contact_phone','紧急电话']]" :key="f[0]" :label="f[1]">
            {{ detail.patient[f[0]] || '-' }}
          </el-descriptions-item>
        </el-descriptions>

        <h4>过敏史（覆盖式维护）</h4>
        <el-select v-if="hasMenu('patient')" v-model="myAllergies" multiple style="width:100%"
                   placeholder="选择过敏症，可清空">
          <el-option v-for="a in allergies" :key="a.allergy_id" :value="a.allergy_id"
                     :label="a.allergy_name" />
        </el-select>
        <el-button v-if="hasMenu('patient')" type="primary" size="small" style="margin-top:8px"
                   @click="saveAllergies">保存过敏史</el-button>

        <h4>最近预约（最近 10 条）</h4>
        <el-table :data="detail.recent_appointments" size="small">
          <el-table-column prop="appt_id" label="预约号" width="80" />
          <el-table-column prop="appt_time" label="时间" width="150">
            <template #default="{ row }">{{ (row.appt_time || '').replace('T', ' ').slice(0, 16) }}</template>
          </el-table-column>
          <el-table-column prop="doctor_name" label="牙医" width="90" />
          <el-table-column label="状态">
            <template #default="{ row }">
              {{ row.visited ? '已到诊' : row.no_show ? '爽约' : row.cancel_flag ? '已取消' : '待到诊' }}
            </template>
          </el-table-column>
        </el-table>
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { listPatients, createPatient, getPatient, updatePatient, setAllergies, getAllergies } from '../api'
import { hasMenu } from '../store'

const keyword = ref(''), items = ref([]), total = ref(0), page = ref(1), size = 20
const loading = ref(false), saving = ref(false)
const dlg = ref(false), editId = ref('')
const form = reactive({})
const drawer = ref(false), detail = ref(null), detailId = ref('')
const allergies = ref([]), myAllergies = ref([])

async function load(p = page.value) {
  page.value = p; loading.value = true
  try {
    const r = await listPatients({ keyword: keyword.value, page: p, size })
    items.value = r.items; total.value = r.total
  } finally { loading.value = false }
}

function openCreate() {
  editId.value = ''
  Object.assign(form, { name: '', phone: '', birth_date: '', bill_address: '', email: '',
                        emerg_contact_name: '', emerg_contact_phone: '' })
  dlg.value = true
}
async function openEdit(row) {
  editId.value = row.patient_id
  const d = await getPatient(row.patient_id)
  Object.assign(form, d.patient)
  dlg.value = true
}
async function save() {
  saving.value = true
  try {
    if (editId.value) { await updatePatient(editId.value, form); ElMessage.success('已保存') }
    else {
      const r = await createPatient(form)
      ElMessage.success(`建档成功：${r.patient_id}（手机号 ${form.phone} 可用于登录找回）`)
    }
    dlg.value = false; load(1)
  } finally { saving.value = false }
}

async function openDetail(row) {
  detailId.value = row.patient_id
  drawer.value = true
  detail.value = await getPatient(row.patient_id)
  myAllergies.value = detail.value.allergies.map((a) => a.allergy_id)
}
async function saveAllergies() {
  const r = await setAllergies(detailId.value, myAllergies.value)
  ElMessage.success(`${r.msg}（${r.count} 项）`)
  detail.value = await getPatient(detailId.value)
}

onMounted(async () => {
  load(1)
  allergies.value = await getAllergies()
})
</script>
