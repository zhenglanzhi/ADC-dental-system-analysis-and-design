// 本地日期工具：返回"今天"的 YYYY-MM-DD（按浏览器本地时区）
// 注意不能用 toISOString()，那是 UTC，北京时间 0:00~8:00 会差一天
export function localToday() {
  const d = new Date()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${m}-${day}`
}
