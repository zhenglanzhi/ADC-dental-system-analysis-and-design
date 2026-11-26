const api = require('../../utils/api')

Page({
  data: { patient: { allergies: [] } },

  onShow() {
    const app = getApp()
    if (!app.globalData.token) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    api.me().then((p) => {
      p.avatarText = (p.name || '患').charAt(0)
      this.setData({ patient: p })
      app.globalData.patient = p
    }).catch(() => {})
  },

  logout() {
    const app = getApp()
    app.globalData.token = ''
    app.globalData.patient = null
    wx.reLaunch({ url: '/pages/login/login' })
  },
})
