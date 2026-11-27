<template>
  <header class="staff-header">
    <button class="staff-brand" type="button" @click="router.push('/scan')">
      <span class="brand-mark">G</span>
      <span class="brand-text">
        <strong>毕业典礼</strong>
        <small>签到与舞台</small>
      </span>
    </button>

    <nav class="staff-nav" aria-label="工作人员导航">
      <RouterLink to="/scan" class="staff-nav-link">入口签到</RouterLink>
      <RouterLink to="/stage" class="staff-nav-link">舞台工作台</RouterLink>
      <RouterLink to="/display" class="staff-nav-link">显示页</RouterLink>
    </nav>

    <div class="staff-user">
      <span class="staff-user-name">{{ auth.user?.display_name }}</span>
      <el-button text size="small" @click="handleLogout">退出</el-button>
    </div>
  </header>
</template>

<script setup lang="ts">
import { RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()

async function handleLogout(): Promise<void> {
  await auth.logout()
  await router.replace('/login')
}
</script>