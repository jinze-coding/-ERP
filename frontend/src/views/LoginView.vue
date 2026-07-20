<template>
  <div class="login-page">
    <div class="login-bg" :style="backgroundStyle" aria-hidden="true"></div>
    <div class="login-overlay" aria-hidden="true"></div>
    <div class="login-scene" aria-hidden="true">
      <div class="scene-ground"></div>
      <div class="machine machine-excavator">
        <div class="excavator-arm">
          <div class="excavator-forearm"></div>
          <div class="excavator-bucket"></div>
        </div>
        <div class="machine-body"></div>
        <div class="machine-track"></div>
      </div>
      <div class="machine machine-conveyor">
        <div class="conveyor-belt"></div>
        <div class="conveyor-pillar pillar-left"></div>
        <div class="conveyor-pillar pillar-right"></div>
        <div class="ore-flow"></div>
      </div>
      <div class="dust dust-a"></div>
      <div class="dust dust-b"></div>
    </div>

    <div class="login-card">
      <h1 class="title">矿石大宗贸易ERP</h1>
      <p class="subtitle">管理员登录</p>
      <el-form @submit.prevent="handleLogin">
        <el-form-item>
          <el-input
            v-model="form.username"
            placeholder="用户名"
            prefix-icon="User"
            size="large"
            @keyup.enter="handleLogin"
          />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="form.password"
            type="password"
            placeholder="密码"
            prefix-icon="Lock"
            size="large"
            @keyup.enter="handleLogin"
          />
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="login-button"
            @click="handleLogin"
          >
            登录
          </el-button>
        </el-form-item>
      </el-form>
      <p v-if="error" class="error-msg">{{ error }}</p>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import axios from 'axios'
import { useRouter } from 'vue-router'
import loginBg from '@/assets/login-mine-dark-bg.png'

const router = useRouter()
const form = ref({ username: '', password: '' })
const loading = ref(false)
const error = ref('')

const backgroundStyle = computed(() => ({
  backgroundImage: `url(${loginBg})`,
}))

const handleLogin = async () => {
  if (!form.value.username || !form.value.password) {
    error.value = '请输入用户名和密码'
    return
  }

  loading.value = true
  error.value = ''

  try {
    const { data } = await axios.post('/api/auth/login/', {
      username: form.value.username,
      password: form.value.password,
    })
    localStorage.setItem('access_token', data.access)
    localStorage.setItem('refresh_token', data.refresh)
    router.push('/')
  } catch (e) {
    error.value = '用户名或密码错误'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  position: relative;
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background: #e8edf2;
}

.login-bg,
.login-overlay,
.login-scene {
  position: absolute;
  inset: 0;
}

.login-bg {
  background-position: center center;
  background-repeat: no-repeat;
  background-size: cover;
  transform: scale(1.018);
  opacity: .7;
  filter: grayscale(1) saturate(0) brightness(1.04) contrast(.9);
}

.login-overlay {
  background:
    radial-gradient(circle at 50% 44%, rgba(255, 255, 255, .42) 0%, rgba(244, 247, 250, .24) 48%, rgba(221, 228, 235, .36) 100%),
    linear-gradient(90deg, rgba(236, 241, 246, .44) 0%, rgba(250, 251, 252, .26) 48%, rgba(234, 239, 244, .46) 100%),
    linear-gradient(180deg, rgba(255, 255, 255, .2) 0%, rgba(211, 219, 228, .32) 100%);
  backdrop-filter: blur(1px);
}

.login-scene {
  display: none;
}

.scene-ground {
  position: absolute;
  inset: auto 0 0 0;
  height: 22vh;
  background: linear-gradient(180deg, rgba(230, 237, 245, 0) 0%, rgba(207, 217, 229, .46) 42%, rgba(193, 205, 220, .66) 100%);
}

.machine {
  position: absolute;
  bottom: 6vh;
  opacity: .16;
  filter: drop-shadow(0 16px 24px rgba(53, 72, 96, .16));
}

.machine-excavator {
  left: 7vw;
  width: 260px;
  height: 160px;
}

.machine-body {
  position: absolute;
  left: 48px;
  bottom: 46px;
  width: 118px;
  height: 50px;
  border-radius: 18px 20px 12px 14px;
  background: linear-gradient(180deg, rgba(77, 84, 92, 0.95), rgba(37, 41, 46, 0.98));
}

.machine-body::before {
  content: "";
  position: absolute;
  left: 66px;
  top: -26px;
  width: 42px;
  height: 30px;
  border-radius: 12px 12px 6px 6px;
  background: rgba(58, 64, 72, 0.95);
}

.machine-track {
  position: absolute;
  left: 24px;
  bottom: 20px;
  width: 176px;
  height: 26px;
  border-radius: 20px;
  background: linear-gradient(180deg, rgba(54, 58, 63, 0.98), rgba(23, 26, 30, 0.98));
}

.machine-track::before,
.machine-track::after {
  content: "";
  position: absolute;
  top: 7px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: rgba(103, 110, 118, 0.6);
  animation: track-roll 8s linear infinite;
}

.machine-track::before {
  left: 28px;
}

.machine-track::after {
  right: 28px;
}

.excavator-arm {
  position: absolute;
  left: 122px;
  bottom: 82px;
  width: 96px;
  height: 18px;
  border-radius: 10px;
  background: linear-gradient(90deg, rgba(72, 78, 85, 0.98), rgba(45, 49, 55, 0.96));
  transform-origin: 8% 50%;
  animation: excavator-swing 10s ease-in-out infinite;
}

.excavator-forearm {
  position: absolute;
  right: -8px;
  top: -2px;
  width: 76px;
  height: 14px;
  border-radius: 10px;
  background: linear-gradient(90deg, rgba(79, 85, 93, 0.96), rgba(40, 45, 50, 0.96));
  transform-origin: 8% 50%;
  animation: excavator-forearm 10s ease-in-out infinite;
}

.excavator-bucket {
  position: absolute;
  right: -22px;
  top: 1px;
  width: 24px;
  height: 22px;
  border-radius: 0 0 14px 14px;
  border: 4px solid rgba(68, 74, 82, 0.95);
  border-top: 0;
  transform: rotate(28deg);
  animation: bucket-tilt 10s ease-in-out infinite;
}

.machine-conveyor {
  right: 6vw;
  width: 340px;
  height: 180px;
}

.conveyor-belt {
  position: absolute;
  right: 24px;
  bottom: 84px;
  width: 200px;
  height: 16px;
  border-radius: 12px;
  background: linear-gradient(90deg, rgba(89, 96, 103, 0.9), rgba(36, 39, 43, 0.96));
  transform: rotate(-17deg);
  transform-origin: right center;
}

.conveyor-belt::after {
  content: "";
  position: absolute;
  inset: 3px 14px;
  border-radius: 10px;
  background: repeating-linear-gradient(90deg, rgba(124, 132, 140, 0.26) 0 12px, rgba(35, 38, 42, 0.05) 12px 24px);
  animation: belt-run 14s linear infinite;
}

.conveyor-pillar {
  position: absolute;
  width: 16px;
  background: linear-gradient(180deg, rgba(77, 83, 90, 0.92), rgba(30, 33, 37, 0.95));
  bottom: 34px;
}

.pillar-left {
  left: 152px;
  height: 76px;
}

.pillar-right {
  right: 58px;
  height: 118px;
}

.ore-flow {
  position: absolute;
  right: 62px;
  bottom: 58px;
  width: 18px;
  height: 74px;
  background: linear-gradient(180deg, rgba(147, 149, 152, 0.24), rgba(88, 92, 96, 0.04));
  clip-path: polygon(40% 0, 60% 0, 100% 100%, 0 100%);
  animation: ore-pour 6s ease-in-out infinite;
}

.dust {
  position: absolute;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(205, 210, 214, 0.16) 0%, rgba(205, 210, 214, 0.03) 56%, transparent 74%);
  filter: blur(3px);
}

.dust-a {
  right: 18vw;
  bottom: 10vh;
  width: 110px;
  height: 70px;
  animation: dust-float 12s ease-in-out infinite;
}

.dust-b {
  left: 18vw;
  bottom: 13vh;
  width: 96px;
  height: 62px;
  animation: dust-float 10s ease-in-out infinite reverse;
}

.login-card {
  position: relative;
  z-index: 2;
  width: 400px;
  padding: 42px 40px 38px;
  border-radius: 20px;
  border: 1px solid rgba(203, 213, 225, .9);
  background: rgba(255, 255, 255, .96);
  box-shadow: 0 28px 76px rgba(61, 75, 95, .22), inset 0 1px 0 rgba(255, 255, 255, .96);
  backdrop-filter: blur(18px) saturate(105%);
  -webkit-backdrop-filter: blur(18px) saturate(105%);
  transform: none !important;
}

.login-card::before {
  content: "";
  position: absolute;
  top: 0;
  left: 48px;
  right: 48px;
  height: 2px;
  border-radius: 0 0 2px 2px;
  background: linear-gradient(90deg, transparent, rgba(234, 138, 47, .8), rgba(139, 160, 184, .65), transparent);
}

.login-card:hover {
  transform: none !important;
  box-shadow: 0 32px 84px rgba(61, 75, 95, .25), inset 0 1px 0 rgba(255, 255, 255, .98);
}

.title {
  margin-bottom: 6px;
  text-align: center;
  font-size: 22px;
  font-weight: 700;
  color: var(--erp-text);
  letter-spacing: .04em;
}

.subtitle {
  margin-bottom: 28px;
  text-align: center;
  color: var(--erp-text-muted);
  font-size: 14px;
}

.login-button {
  width: 100%;
  min-height: 46px;
  box-shadow: 0 12px 28px rgba(47, 100, 214, .28);
}

.login-card :deep(.el-input__wrapper) {
  min-height: 46px;
  background: rgba(248, 250, 252, .96);
  box-shadow: 0 0 0 1px rgba(203, 213, 225, .9) inset, 0 6px 16px rgba(58, 72, 92, .08) !important;
}

.login-card :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1px var(--erp-primary) inset, 0 7px 18px rgba(47, 100, 214, .12) !important;
}

.login-card :deep(.el-input__inner) {
  color: #202a35;
}

.error-msg {
  margin-top: 8px;
  color: var(--erp-danger);
  text-align: center;
  font-size: 13px;
}

@keyframes excavator-swing {
  0%, 100% { transform: rotate(-8deg); }
  45% { transform: rotate(5deg); }
  65% { transform: rotate(2deg); }
}

@keyframes excavator-forearm {
  0%, 100% { transform: rotate(26deg); }
  45% { transform: rotate(10deg); }
  65% { transform: rotate(18deg); }
}

@keyframes bucket-tilt {
  0%, 100% { transform: rotate(28deg); }
  45% { transform: rotate(54deg); }
  65% { transform: rotate(36deg); }
}

@keyframes belt-run {
  from { background-position: 0 0; }
  to { background-position: 48px 0; }
}

@keyframes ore-pour {
  0%, 100% { opacity: 0.18; transform: scaleY(0.86); transform-origin: top; }
  50% { opacity: 0.5; transform: scaleY(1); transform-origin: top; }
}

@keyframes dust-float {
  0%, 100% { transform: translate3d(0, 0, 0) scale(1); opacity: 0.24; }
  50% { transform: translate3d(14px, -8px, 0) scale(1.08); opacity: 0.34; }
}

@keyframes track-roll {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

@media (max-width: 900px) {
  .login-scene {
    height: 28vh;
    opacity: 0.7;
  }

  .machine-excavator {
    left: -4vw;
    transform: scale(0.78);
    transform-origin: left bottom;
  }

  .machine-conveyor {
    right: -7vw;
    transform: scale(0.76);
    transform-origin: right bottom;
  }

  .login-card {
    width: min(380px, calc(100vw - 32px));
  }
}
</style>
