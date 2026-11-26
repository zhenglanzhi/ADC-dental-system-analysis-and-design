/** 请求封装：自动带 token，401 跳登录 */
const app = getApp()

function request(path, method = 'GET', data = null) {
  return new Promise((resolve, reject) => {
    wx.request({
      url: app.globalData.baseUrl + path,
      method,
      data,
      header: app.globalData.token
        ? { Authorization: 'Bearer ' + app.globalData.token }
        : {},
      success(res) {
        if (res.statusCode === 401) {
          app.globalData.token = ''
          app.globalData.patient = null
          wx.reLaunch({ url: '/pages/login/login' })
          reject(new Error('登录失效'))
          return
        }
        if (res.statusCode >= 200 && res.statusCode < 300) resolve(res.data)
        else reject(new Error(typeof res.data.detail === 'string' ? res.data.detail : '请求失败'))
      },
      fail() { reject(new Error('网络异常，请确认后端已启动')) },
    })
  })
}

module.exports = {
  request,
  login: (phone, birth_date) => request('/api/portal/login', 'POST', { phone, birth_date }),
  me: () => request('/api/portal/me'),
  clinics: () => request('/api/portal/clinics'),
  treatments: () => request('/api/portal/treatments'),
  dentists: () => request('/api/portal/dentists'),
  slots: (employee_id, work_date) =>
    request(`/api/portal/slots?employee_id=${employee_id}&work_date=${work_date}`),
  daySchedules: (work_date) =>
    request(`/api/portal/day-schedules?work_date=${work_date}`),
  createAppt: (employee_id, work_date, start_time) =>
    request('/api/portal/appointments', 'POST', { employee_id, work_date, start_time }),
  myAppts: () => request('/api/portal/appointments'),
  cancelAppt: (aid, reason) => request(`/api/portal/appointments/${aid}/cancel`, 'POST', { reason }),
  myVisits: () => request('/api/portal/visits'),
}
