const api = require('../../utils/api')

const STATUS_TEXT = {
  pending: '待到诊',
  visited: '已到诊',
  no_show: '已爽约',
  cancel: '已取消',
  // 兼容其他写法
  arrived: '已到诊',
  noshow: '已爽约',
  cancelled: '已取消',
}

Page({
  data: { list: [], canceling: false, cancelId: '', reason: '' },

  onShow() { this.load() },

  load() {
    api.myAppts().then((list) => {
      const arr = list.map((a) => ({ ...a, statusText: STATUS_TEXT[a.status] || a.status }))
      this.setData({ list: arr })
    }).catch((err) => wx.showToast({ title: err.message, icon: 'none' }))
  },

  askCancel(e) {
    this.setData({ canceling: true, cancelId: e.currentTarget.dataset.id, reason: '' })
  },
  closeMask() { this.setData({ canceling: false }) },
  onReason(e) { this.setData({ reason: e.detail.value }) },

  doCancel() {
    const { cancelId, reason } = this.data
    if (!reason.trim()) {
      wx.showToast({ title: '取消原因必填', icon: 'none' })
      return
    }
    api.cancelAppt(cancelId, reason.trim()).then(() => {
      this.setData({ canceling: false })
      wx.showToast({ title: '已取消', icon: 'success' })
      this.load()
    }).catch((err) => wx.showToast({ title: err.message, icon: 'none' }))
  },
})
