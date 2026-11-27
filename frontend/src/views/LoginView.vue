<template>
  <div class="login-page">
    <main class="login-content">
      <div class="login-brand">
        <span class="site-brand-mark">G</span>
        <span class="site-brand-text">
          Graduation Day
          <small>2026 届毕业典礼</small>
        </span>
      </div>

      <h1>签到与舞台管理</h1>
      <p class="login-sub">工作人员登录后，可完成入口签到与舞台队列管理。</p>

      <el-form class="login-form" @submit.prevent="submit">
        <el-form-item>
          <el-input
            v-model="username"
            class="login-input"
            size="large"
            placeholder="账号，例如 entry01"
            autocomplete="username"
            @keyup.enter="submit"
          />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="password"
            class="login-input"
            size="large"
            type="password"
            show-password
            placeholder="密码"
            autocomplete="current-password"
            @keyup.enter="submit"
          />
        </el-form-item>
      </el-form>

      <el-alert
        v-if="error"
        :title="error"
        type="error"
        show-icon
        :closable="false"
        class="login-alert"
      />

      <el-button
        type="primary"
        size="large"
        class="login-submit"
        :loading="loading"
        @click="submit"
      >
        登录
      </el-button>

      <div class="login-links">
        <span>演示账号</span>
        <button type="button" @click="fill('admin', 'Admin@12345')">管理员</button>
        <button type="button" @click="fill('entry01', 'Staff@12345')">入口</button>
        <button type="button" @click="fill('stage01', 'Staff@12345')">舞台</button>
      </div>
    </main>

    <p class="login-foot">手机端请使用手动输入编号；HTTPS 环境下可启用摄像头扫码。</p>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { messageOf } from '../utils/errors'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const username = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')

function fill(user: string, pass: string): void {
  username.value = user
  password.value = pass
  error.value = ''
}

async function submit(): Promise<void> {
  if (loading.value) return
  error.value = ''
  if (!username.value.trim() || !password.value) {
    error.value = '请输入账号和密码'
    return
  }

  loading.value = true
  try {
    const user = await auth.login(username.value.trim(), password.value)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : ''
    const fallback = user.role === 'admin' ? '/admin/dashboard' : '/scan'
    await router.replace(redirect.startsWith('/') ? redirect : fallback)
  } catch (err) {
    error.value = messageOf(err)
  } finally {
    loading.value = false
  }
}
</script>