const api = require('../../utils/api')

Page({
  data: {
    mode: 'dentist', // dentist=按医生挂号 / date=按日期挂号
    clinics: [], treatments: [], dentists: [], dates: [], slots: [],
    dayGroups: [],
    selClinic: '', selTreat: '', selDentist: '', selDate: '', selSlot: '',
    slotHint: '该日无排班，请换日期或其他牙医',
    dayHint: '所选诊所在该日暂无牙医排班，请换日期',
  },

  onLoad() {
    api.clinics().then((list) => this.setData({ clinics: list }))
    api.treatments().then((list) => this.setData({ treatments: list }))
    api.dentists().then((list) => this.setData({ dentists: list }))
    // 未来 7 天
    const dates = []
    const week = ['日', '一', '二', '三', '四', '五', '六']
    for (let i = 1; i <= 7; i++) {
      const dt = new Date(Date.now() + i * 86400000)
      const y = dt.getFullYear()
      const m = String(dt.getMonth() + 1).padStart(2, '0')
      const day = String(dt.getDate()).padStart(2, '0')
      dates.push({ date: `${y}-${m}-${day}`, label: `${m}-${day}\n周${week[dt.getDay()]}` })
    }
    this.setData({ dates })
  },

  // 切换挂号方式：保留诊所与项目选择，清空后续选择
  setMode(e) {
    const m = e.currentTarget.dataset.mode
    if (m === this.data.mode) return
    this.setData({ mode: m, selDentist: '', selDate: '', selSlot: '', slots: [], dayGroups: [] })
  },

  pickClinic(e) {
    // 换诊所后清空已选时段，避免跨诊所预约
    this.setData({ selClinic: e.currentTarget.dataset.id, selSlot: '', slots: [], dayGroups: [] })
    if (this.data.mode === 'dentist' && this.data.selDentist && this.data.selDate) this.loadSlots()
    if (this.data.mode === 'date' && this.data.selDate) this.loadDay()
  },
  pickTreat(e) { this.setData({ selTreat: e.currentTarget.dataset.id }) },
  pickDentist(e) {
    this.setData({ selDentist: e.currentTarget.dataset.id, selDate: '', selSlot: '', slots: [] })
  },
  pickDate(e) {
    const d = e.currentTarget.dataset.id
    this.setData({ selDate: d, selSlot: '', slots: [], dayGroups: [] })
    if (this.data.mode === 'dentist') this.loadSlots()
    else this.loadDay()
  },
  pickSlot(e) {
    if (!e.currentTarget.dataset.ok) return
    this.setData({ selSlot: e.currentTarget.dataset.id })
  },
  // 按日期挂号：点某牙医的某个时段
  pickDaySlot(e) {
    if (!e.currentTarget.dataset.ok) return
    this.setData({ selDentist: e.currentTarget.dataset.eid, selSlot: e.currentTarget.dataset.hm })
  },

  loadSlots() {
    const { selDentist, selDate, selClinic } = this.data
    if (!selDentist || !selDate) return
    api.slots(selDentist, selDate).then((res) => {
      // 仅显示所选诊所的排班时段（UC15 步骤 5）
      const raw = res.slots || []
      const slots = raw
        .filter((s) => s.clinic_id === selClinic)
        .map((s) => ({
          schedule_id: s.schedule_id,
          hm: s.start_time.slice(11, 16),                       // 传给后端只认 HH:MM
          label: `${s.start_time.slice(11, 16)}-${s.end_time.slice(11, 16)}`,
          available: s.available,
        }))
      this.setData({
        slots,
        slotHint: (!slots.length && raw.length)
          ? '该牙医当日在所选诊所没有排班，请换诊所或换牙医'
          : '该日无排班，请换日期或其他牙医',
      })
    }).catch((err) => wx.showToast({ title: err.message, icon: 'none' }))
  },

  // 按日期挂号：一次取当天全部牙医排班，按诊所过滤后按牙医分组
  loadDay() {
    const { selDate, selClinic } = this.data
    if (!selDate || !selClinic) return
    api.daySchedules(selDate).then((res) => {
      const raw = (res.schedules || []).filter((s) => s.clinic_id === selClinic)
      const map = {}
      raw.forEach((s) => {
        if (!map[s.employee_id]) {
          map[s.employee_id] = {
            employee_id: s.employee_id,
            name: s.dentist_name,
            qualifications: s.qualifications,
            slots: [],
          }
        }
        map[s.employee_id].slots.push({
          schedule_id: s.schedule_id, hm: s.hm, label: s.label, available: s.available,
        })
      })
      const dayGroups = Object.values(map)
      this.setData({ dayGroups, dayHint: '所选诊所在该日暂无牙医排班，请换日期' })
    }).catch((err) => wx.showToast({ title: err.message, icon: 'none' }))
  },

  submit() {
    const { selDentist, selDate, selSlot } = this.data
    if (!selDentist || !selDate || !selSlot) {
      wx.showToast({ title: '请先完成选择后再确认预约', icon: 'none' })
      return
    }
    api.createAppt(selDentist, selDate, selSlot).then(() => {
      wx.showToast({ title: '预约成功', icon: 'success' })
      setTimeout(() => wx.navigateTo({ url: '/pages/appointments/appointments' }), 800)
    }).catch((err) => wx.showToast({ title: err.message, icon: 'none' }))
  },
})
