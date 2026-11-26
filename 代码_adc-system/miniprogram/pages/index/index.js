const api = require('../../utils/api')

Page({
  data: { patient: { allergies: [] }, clinics: [] },

  onShow() { this.load() },

  load() {
    const app = getApp()
    if (!app.globalData.token) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    api.me().then((p) => {
      p.allergyText = (p.allergies || []).map((a) => a.allergy_name || a[Object.keys(a)[0]]).join('、')
      // allergies 可能是对象数组，取任一字段兜底
      if (!p.allergyText && (p.allergies || []).length) {
        p.allergyText = p.allergies.map((a) => a.allergy_id).join('、')
      }
      p.avatarText = (p.name || '患').charAt(0)
      this.setData({ patient: p })
      app.globalData.patient = p
    }).catch(() => {})
    api.clinics().then((list) => this.setData({ clinics: list })).catch(() => {})
  },

  goBook() { wx.navigateTo({ url: '/pages/book/book' }) },
  goAppts() { wx.navigateTo({ url: '/pages/appointments/appointments' }) },
  goVisits() { wx.navigateTo({ url: '/pages/visits/visits' }) },
  goMe() { wx.switchTab({ url: '/pages/me/me' }) },
})
