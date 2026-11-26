const api = require('../../utils/api')

Page({
  data: { list: [], loaded: false },

  onShow() { this.load() },

  async load() {
    if (!getApp().globalData.token) { wx.reLaunch({ url: '/pages/login/login' }); return }
    try {
      this.setData({ list: await api.myVisits(), loaded: true })
    } catch (e) {
      wx.showToast({ title: e.message, icon: 'none' })
      this.setData({ loaded: true })
    }
  },
})
