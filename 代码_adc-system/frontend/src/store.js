import { reactive } from 'vue'

/** 登录态：token + 用户 + 角色 + 菜单权限码（UC12 角色→菜单） */
export const auth = reactive(
  JSON.parse(localStorage.getItem('adc_auth') || 'null') || {
    token: '', user: null, roles: [], role_names: [], menus: [],
  },
)

export function saveAuth(data) {
  Object.assign(auth, data)
  localStorage.setItem('adc_auth', JSON.stringify({
    token: auth.token, user: auth.user, roles: auth.roles,
    role_names: auth.role_names, menus: auth.menus,
  }))
}

export function clearAuth() {
  auth.token = ''; auth.user = null; auth.roles = []; auth.role_names = []; auth.menus = []
  localStorage.removeItem('adc_auth')
}

export function hasMenu(...codes) {
  return codes.some((c) => auth.menus.includes(c))
}
