<template>
  <el-container style="height: 100vh">
    <el-aside width="210px" style="background:#1d2b36">
      <div style="height:60px;display:flex;align-items:center;justify-content:center;color:#fff">
        <b>ADC 牙科管理系统</b>
      </div>
      <el-menu :default-active="$route.path" router background-color="#1d2b36"
               text-color="#cfd8dc" active-text-color="#409EFF" style="border-right:none">
        <el-menu-item v-for="m in visibleMenus" :key="m.path" :index="m.path">
          <el-icon><component :is="m.icon" /></el-icon>
          <span>{{ m.title }}</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header style="background:#fff;display:flex;align-items:center;justify-content:space-between;
                        border-bottom:1px solid #e6e6e6;height:60px">
        <span style="font-size:17px;font-weight:600">{{ $route.meta.title }}</span>
        <el-dropdown @command="onCommand">
          <span style="cursor:pointer;display:flex;align-items:center;gap:6px">
            <el-avatar :size="32" style="background:#409EFF">{{ (auth.user?.name || 'U')[0] }}</el-avatar>
            <span>{{ auth.user?.name }}</span>
            <el-tag size="small" type="info">{{ auth.role_names?.join(' / ') }}</el-tag>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="logout">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </el-header>
      <el-main style="padding:16px;overflow:auto">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { auth, clearAuth, hasMenu } from '../store'

const router = useRouter()

/* 菜单与后端 t_menu 权限码一致（UC12 下发） */
const allMenus = [
  { perm: ['dashboard'],    path: '/dashboard',    title: '工作台',     icon: 'Odometer' },
  { perm: ['patient'],      path: '/patients',     title: '患者管理',   icon: 'User' },
  { perm: ['appointment'],  path: '/appointments', title: '预约管理',   icon: 'Calendar' },
  { perm: ['visit', 'invoice'], path: '/visits',   title: '就诊与结算', icon: 'FirstAidKit' },
  { perm: ['report'],       path: '/reports',      title: '报表中心',   icon: 'TrendCharts' },
  { perm: ['cost'],         path: '/costs',        title: '成本与激励', icon: 'Coin' },
  { perm: ['employee'],     path: '/admin',        title: '系统管理',   icon: 'Setting' },
]
const visibleMenus = computed(() => allMenus.filter((m) => hasMenu(...m.perm)))

function onCommand(cmd) {
  if (cmd === 'logout') { clearAuth(); router.push('/login') }
}
</script>
