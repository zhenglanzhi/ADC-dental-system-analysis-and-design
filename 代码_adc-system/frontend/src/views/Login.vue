<template>
  <div class="login-page">
    <!-- 左侧品牌区 -->
    <div class="brand-panel">
      <div class="brand-inner">
        <div class="brand-logo">
          <div class="brand-mark">ADC</div>
          <div>
            <div class="brand-name">ADC 牙科连锁</div>
            <div class="brand-en">Andrew Dental Care</div>
          </div>
        </div>

        <h1 class="brand-title">牙科连锁综合<br/>管理系统</h1>
        <p class="brand-sub">覆盖患者建档 · 排班 · 预约 · 就诊 · 结算 · 报表全业务链</p>

        <ul class="brand-features">
          <li>
            <span class="dot"></span>
            <div>
              <b>多诊所连锁管理</b>
              <i>15 家诊所主数据统一维护，排班与预约跨店协同</i>
            </div>
          </li>
          <li>
            <span class="dot"></span>
            <div>
              <b>角色权限控制（RBAC）</b>
              <i>CEO / 管理员 / 财务 / 前台 / 牙医按权限码展示菜单</i>
            </div>
          </li>
          <li>
            <span class="dot"></span>
            <div>
              <b>患者小程序自助预约</b>
              <i>与网页端共用同一套排班数据，状态实时同步</i>
            </div>
          </li>
        </ul>

      </div>

      <!-- 装饰圆 -->
      <div class="deco deco-1"></div>
      <div class="deco deco-2"></div>
      <div class="deco deco-3"></div>
    </div>

    <!-- 右侧登录区 -->
    <div class="form-panel">
      <div class="form-box">
        <h2 class="form-title">欢迎登录</h2>
        <p class="form-sub">员工管理端</p>

        <el-form @keyup.enter="doLogin">
          <div class="field-label">员工编号 / 手机号</div>
          <el-form-item>
            <el-input v-model="form.employee_id" placeholder="如 E002 或手机号" size="large" clearable>
              <template #prefix><el-icon><User /></el-icon></template>
            </el-input>
          </el-form-item>
          <div class="field-label">登录口令</div>
          <el-form-item>
            <el-input v-model="form.password" type="password" placeholder="请输入口令" size="large" show-password>
              <template #prefix><el-icon><Lock /></el-icon></template>
            </el-input>
          </el-form-item>
          <el-button type="primary" size="large" class="login-btn" :loading="loading" @click="doLogin">
            {{ loading ? '登录中…' : '登 录' }}
          </el-button>
        </el-form>

        <el-divider class="demo-divider">可用演示账号登录</el-divider>
        <div class="demo-grid">
          <div v-for="d in demos" :key="d.id" class="demo-chip" :class="'chip-' + d.tag" @click="quick(d)">
            <span class="chip-id">{{ d.id }}</span>
            <span class="chip-name">{{ d.name }}</span>
            <span class="chip-role">{{ d.role }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { apiLogin } from '../api'
import { saveAuth } from '../store'

const router = useRouter()
const demoPwd = 'adc123456'
const demos = [
  { id: 'E001', name: 'Andrew Chen', role: 'CEO',       tag: 'danger'  },
  { id: 'E002', name: '周敏',   role: '系统管理员',     tag: 'primary' },
  { id: 'E003', name: '黄丽华', role: '财务',           tag: 'warning' },
  { id: 'E005', name: '许静',   role: '前台客服',       tag: 'success' },
  { id: 'E008', name: '张明远', role: '牙医',           tag: 'info'    },
]
const form = reactive({ employee_id: '', password: '' })
const loading = ref(false)

function quick(d) { form.employee_id = d.id; form.password = demoPwd; doLogin() }

async function doLogin() {
  if (!form.employee_id || !form.password) { ElMessage.warning('请输入账号与口令'); return }
  loading.value = true
  try {
    const data = await apiLogin(form)
    saveAuth(data)
    ElMessage.success(`欢迎，${data.user.name}（${data.role_names.join('/')}）`)
    router.push('/dashboard')
  } finally { loading.value = false }
}
</script>

<style scoped>
.login-page { height: 100vh; display: flex; overflow: hidden; }

/* ---------- 左侧品牌区 ---------- */
.brand-panel {
  flex: 1.15; position: relative; color: #fff;
  background: linear-gradient(135deg, #10283c 0%, #1d4e6b 55%, #2a7a9e 100%);
  display: flex; align-items: center; overflow: hidden;
}
.brand-inner { position: relative; z-index: 2; padding: 0 8%; max-width: 640px; }

.brand-logo { display: flex; align-items: center; gap: 16px; margin-bottom: 56px; }
.brand-mark {
  width: 56px; height: 56px; line-height: 56px; text-align: center;
  background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.35);
  border-radius: 16px; font-size: 20px; font-weight: 700; letter-spacing: 1px;
  backdrop-filter: blur(4px);
}
.brand-name { font-size: 20px; font-weight: 600; letter-spacing: 1px; }
.brand-en { font-size: 12px; color: rgba(255,255,255,.55); letter-spacing: 2px; text-transform: uppercase; }

.brand-title { font-size: 42px; line-height: 1.3; font-weight: 700; margin: 0 0 16px; letter-spacing: 2px; }
.brand-sub { font-size: 15px; color: rgba(255,255,255,.75); margin: 0 0 44px; letter-spacing: 1px; }

.brand-features { list-style: none; margin: 0; padding: 0; }
.brand-features li { display: flex; gap: 14px; margin-bottom: 26px; }
.brand-features b { display: block; font-size: 16px; font-weight: 600; margin-bottom: 4px; }
.brand-features i { font-style: normal; font-size: 13px; color: rgba(255,255,255,.6); }
.dot {
  flex: none; width: 10px; height: 10px; margin-top: 6px; border-radius: 50%;
  background: #6fc7e8; box-shadow: 0 0 0 4px rgba(111,199,232,.2);
}
.deco { position: absolute; border-radius: 50%; will-change: transform; }
.deco-1 { width: 420px; height: 420px; right: -140px; top: -140px; background: rgba(255,255,255,.05); animation: drift-a 14s ease-in-out infinite; }
.deco-2 { width: 260px; height: 260px; right: 60px; bottom: -90px; background: rgba(111,199,232,.12); animation: drift-b 11s ease-in-out infinite; }
.deco-3 { width: 120px; height: 120px; left: -40px; bottom: 120px; background: rgba(255,255,255,.06); animation: drift-c 9s ease-in-out infinite; }
@keyframes drift-a {
  0%, 100% { transform: translate(0, 0) scale(1); }
  25%      { transform: translate(-60px, 35px) scale(1.04); }
  50%      { transform: translate(-110px, 90px) scale(1.08); }
  75%      { transform: translate(-45px, 60px) scale(1.05); }
}
@keyframes drift-b {
  0%, 100% { transform: translate(0, 0) scale(1); }
  30%      { transform: translate(-70px, -40px) scale(1.06); }
  60%      { transform: translate(-130px, 30px) scale(1.03); }
}
@keyframes drift-c {
  0%, 100% { transform: translate(0, 0); }
  25%      { transform: translate(45px, -30px); }
  50%      { transform: translate(90px, 25px); }
  75%      { transform: translate(30px, 55px); }
}
@media (prefers-reduced-motion: reduce) {
  .deco-1, .deco-2, .deco-3 { animation: none; }
}

/* ---------- 右侧登录区 ---------- */
.form-panel { flex: 1; background: #f7f9fb; display: flex; align-items: center; justify-content: center; }
.form-box { width: 84%; max-width: 420px; }

.form-title { font-size: 28px; color: #1d2b36; margin: 0 0 6px; }
.form-sub { font-size: 14px; color: #909399; margin: 0 0 34px; }

.field-label { font-size: 13px; color: #606266; margin-bottom: 6px; }
.form-box :deep(.el-input__wrapper) { border-radius: 10px; box-shadow: 0 0 0 1px #dcdfe6; background: #fff; }
.form-box :deep(.el-input__wrapper.is-focus) { box-shadow: 0 0 0 2px #2a7a9e; }

.login-btn { width: 100%; margin-top: 8px; border-radius: 10px; background: #1d5c8a; border-color: #1d5c8a; }
.login-btn:hover { background: #2a7a9e; border-color: #2a7a9e; }

.demo-divider { margin: 30px 0 18px; }
.demo-divider :deep(.el-divider__text) { font-size: 12px; color: #909399; }

.demo-grid { display: flex; flex-wrap: wrap; gap: 10px; justify-content: center; }
.demo-chip {
  display: flex; align-items: center; gap: 6px; padding: 7px 12px; border-radius: 999px;
  border: 1px solid #e4e7ed; background: #fff; cursor: pointer; font-size: 12px;
  animation: chip-in .45s ease both, chip-float 2.6s ease-in-out infinite;
  transition: box-shadow .15s, border-color .15s, background-color .15s;
}
.demo-chip:hover {
  border-color: #2a7a9e; background: #f0f8fd;
  box-shadow: 0 3px 10px rgba(29,92,138,.12);
}
.demo-chip:nth-child(1) { animation-delay: .05s, .55s; }
.demo-chip:nth-child(2) { animation-delay: .12s, 1.2s; }
.demo-chip:nth-child(3) { animation-delay: .19s, .8s; }
.demo-chip:nth-child(4) { animation-delay: .26s, 1.5s; }
.demo-chip:nth-child(5) { animation-delay: .33s, 1.05s; }
.demo-chip:active { box-shadow: 0 1px 4px rgba(29,92,138,.18); }
@keyframes chip-in {
  from { opacity: 0; transform: translateY(12px) scale(.9); }
  to   { opacity: 1; transform: translateY(0) scale(1); }
}
@keyframes chip-float {
  0%, 100% { transform: translateY(0); }
  50%      { transform: translateY(-7px); }
}
.chip-id { color: #1d5c8a; font-weight: 700; }
.chip-name { color: #303133; }
.chip-role { color: #909399; }

@media (max-width: 900px) {
  .brand-panel { display: none; }
  .form-panel { background: linear-gradient(160deg, #10283c 0%, #1d4e6b 100%); }
  .form-box { background: #fff; padding: 36px 30px; border-radius: 16px; box-shadow: 0 12px 40px rgba(0,0,0,.25); }
}
</style>
