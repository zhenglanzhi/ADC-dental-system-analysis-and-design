import { createRouter, createWebHashHistory } from 'vue-router'
import { auth } from './store'

const routes = [
  { path: '/login', component: () => import('./views/Login.vue') },
  {
    path: '/',
    component: () => import('./layout/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', component: () => import('./views/Dashboard.vue'), meta: { perm: 'dashboard', title: '工作台' } },
      { path: 'patients', component: () => import('./views/Patients.vue'), meta: { perm: 'patient', title: '患者管理' } },
      { path: 'appointments', component: () => import('./views/Appointments.vue'), meta: { perm: 'appointment', title: '预约管理' } },
      { path: 'visits', component: () => import('./views/Visits.vue'), meta: { perm: 'visit', altPerm: 'invoice', title: '就诊与结算' } },
      { path: 'reports', component: () => import('./views/Reports.vue'), meta: { perm: 'report', title: '报表中心' } },
      { path: 'costs', component: () => import('./views/Costs.vue'), meta: { perm: 'cost', title: '成本与激励' } },
      { path: 'admin', component: () => import('./views/Admin.vue'), meta: { perm: 'employee', title: '系统管理' } },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/dashboard' },
]

const router = createRouter({ history: createWebHashHistory(), routes })

router.beforeEach((to) => {
  if (to.path === '/login') {
    if (auth.token) return '/dashboard'
    return true
  }
  if (!auth.token) return '/login'
  const m = to.meta
  if (m.perm && !(auth.menus.includes(m.perm) || (m.altPerm && auth.menus.includes(m.altPerm)))) {
    return '/dashboard'
  }
  return true
})

export default router
