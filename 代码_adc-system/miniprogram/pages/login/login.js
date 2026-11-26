const api = require('../../utils/api')

Page({
  data: {
    phone: '', birth: '', loading: false,
    demo: [
      { name: '何艳', phone: '13917881891', birth: '1999-08-22' },
      { name: '杨涛', phone: '18691051552', birth: '1994-05-01' },
      { name: '杨磊', phone: '13854321036', birth: '1978-05-18' },
    ],
  },

  fill(e) {
    const d = this.data.demo[e.currentTarget.dataset.idx]
    this.setData({ phone: d.phone, birth: d.birth })
  },

  onPhone(e) { this.setData({ phone: e.detail.value }) },
  onBirth(e) { this.setData({ birth: e.detail.value }) },

  async doLogin() {
    const { phone, birth } = this.data
    if (!phone || phone.length !== 11) { wx.showToast({ title: '请输入 11 位手机号', icon: 'none' }); return }
    if (!birth) { wx.showToast({ title: '请选择出生日期', icon: 'none' }); return }
    this.setData({ loading: true })
    try {
      const r = await api.login(phone, birth)
      getApp().globalData.token = r.token
      getApp().globalData.patient = r.patient
      wx.switchTab({ url: '/pages/index/index' })
    } catch (e) {
      wx.showToast({ title: e.message, icon: 'none' })
    } finally { this.setData({ loading: false }) }
  },
})
