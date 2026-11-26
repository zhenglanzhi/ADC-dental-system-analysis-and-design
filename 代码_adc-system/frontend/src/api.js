import axios from 'axios'
import { ElMessage } from 'element-plus'
import { auth, clearAuth } from './store'

const http = axios.create({ baseURL: '/api', timeout: 15000 })

http.interceptors.request.use((cfg) => {
  if (auth.token) cfg.headers.Authorization = `Bearer ${auth.token}`
  return cfg
})

http.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const status = err.response?.status
    const detail = err.response?.data?.detail
    if (status === 401 && auth.token) {
      clearAuth()
      location.href = '#/login'
      ElMessage.error('登录已失效，请重新登录')
    } else {
      ElMessage.error(typeof detail === 'string' ? detail : '请求失败')
    }
    return Promise.reject(err)
  },
)

/* ---------- 认证 UC12 ---------- */
export const apiLogin = (data) => http.post('/auth/login', data)
export const apiMe = () => http.get('/auth/me')

/* ---------- 字典 ---------- */
export const getClinics = () => http.get('/dicts/clinics')
export const getAllergies = () => http.get('/dicts/allergies')
export const getQualifications = () => http.get('/dicts/qualifications')
export const getTreatments = () => http.get('/dicts/treatments')
export const getRoles = () => http.get('/dicts/roles')
export const getMenus = () => http.get('/dicts/menus')
export const getCostTypes = () => http.get('/dicts/cost-types')

/* ---------- UC11 诊所主数据维护 ---------- */
export const createClinic = (data) => http.post('/dicts/clinics', data)
export const updateClinic = (cid, data) => http.put(`/dicts/clinics/${cid}`, data)
export const setClinicStatus = (cid, status) => http.put(`/dicts/clinics/${cid}/status`, { status })

/* ---------- UC13 治疗项目目录维护 ---------- */
export const createTreatment = (data) => http.post('/dicts/treatments', data)
export const updateTreatment = (tid, data) => http.put(`/dicts/treatments/${tid}`, data)
export const setTreatmentStatus = (tid, status) => http.put(`/dicts/treatments/${tid}/status`, { status })

/* ---------- 患者 UC2 ---------- */
export const listPatients = (params) => http.get('/patients', { params })
export const createPatient = (data) => http.post('/patients', data)
export const getPatient = (pid) => http.get(`/patients/${pid}`)
export const updatePatient = (pid, data) => http.put(`/patients/${pid}`, data)
export const setAllergies = (pid, allergy_ids) => http.put(`/patients/${pid}/allergies`, { allergy_ids })

/* ---------- 员工 UC12 / 排班 ---------- */
export const listEmployees = (params) => http.get('/employees', { params })
export const listDentists = () => http.get('/employees/dentists')
export const getEmployee = (eid) => http.get(`/employees/${eid}`)
export const createEmployee = (data) => http.post('/employees', data)
export const updateEmployee = (eid, data) => http.put(`/employees/${eid}`, data)
export const setEmployeeRoles = (eid, role_ids) => http.put(`/employees/${eid}/roles`, { role_ids })
export const setEmployeeQuals = (eid, qual_ids) => http.put(`/employees/${eid}/qualifications`, { role_ids: qual_ids })

export const listSchedules = (params) => http.get('/schedules', { params })
export const createSchedule = (data) => http.post('/schedules', data)
export const generateSchedules = (data) => http.post('/schedules/generate', data)
export const deleteSchedule = (sid) => http.delete(`/schedules/${sid}`)
export const scheduleUsage = (quarter) => http.get('/schedules/usage', { params: { quarter } })

/* ---------- 预约 UC1/UC3 ---------- */
export const listAppointments = (params) => http.get('/appointments', { params })
export const getSlots = (params) => http.get('/appointments/slots', { params })
export const createAppointment = (data) => http.post('/appointments', data)
export const arriveAppointment = (aid, problem_note = '') =>
  http.post(`/appointments/${aid}/arrive`, null, { params: { problem_note } })
export const noShowAppointment = (aid) => http.post(`/appointments/${aid}/no-show`)
export const cancelAppointment = (aid, reason) => http.post(`/appointments/${aid}/cancel`, { reason })

/* ---------- 就诊 UC4 / 结算 UC5 ---------- */
export const listVisits = (params) => http.get('/visits', { params })
export const getVisit = (vid) => http.get(`/visits/${vid}`)
export const addDetail = (vid, data) => http.post(`/visits/${vid}/details`, data)
export const deleteDetail = (vid, did) => http.delete(`/visits/${vid}/details/${did}`)
export const createInvoice = (vid) => http.post(`/visits/${vid}/invoice`)
export const getInvoice = (vid) => http.get(`/visits/${vid}/invoice`)

/* ---------- 成本 UC14 / 激励 UC10 ---------- */
export const listCosts = (params) => http.get('/costs', { params })
export const createCost = (data) => http.post('/costs', data)
export const deleteCost = (cid) => http.delete(`/costs/${cid}`)
export const listIncentives = () => http.get('/incentives')
export const createIncentive = (data) => http.post('/incentives', data)

/* ---------- 报表 UC9 / 愿景度量 ---------- */
export const cancellationRate = (params) => http.get('/reports/cancellation-rate', { params })
export const performanceList = (quarter) => http.get('/reports/performance', { params: { quarter } })
export const generatePerformance = (quarter) =>
  http.post('/reports/performance/generate', null, { params: { quarter } })
export const getDashboard = () => http.get('/reports/dashboard')
