<template>
  <div class="admin-shell">
    <aside class="admin-sidebar">
      <div class="admin-brand">
        <span class="brand-mark">G</span>
        <div>
          <strong>毕业典礼</strong>
          <small>管理后台</small>
        </div>
      </div>

      <nav class="admin-menu" aria-label="管理员导航">
        <RouterLink to="/admin/dashboard" class="admin-menu-item">
          <span class="admin-menu-icon">▦</span>
          数据总览
        </RouterLink>
        <RouterLink to="/admin/participants" class="admin-menu-item">
          <span class="admin-menu-icon">☷</span>
          参与者管理
        </RouterLink>
      </nav>

      <div class="admin-sidebar-footer">
        <div class="admin-user">
          <span class="admin-avatar">{{ auth.user?.display_name?.slice(0, 1) }}</span>
          <div>
            <strong>{{ auth.user?.display_name }}</strong>
            <small>管理员</small>
          </div>
        </div>
        <el-button text @click="handleLogout">退出登录</el-button>
      </div>
    </aside>

    <main class="admin-main">
      <RouterView />
    </main>
  </div>
</template>

<script setup lang="ts">
import { RouterLink, RouterView, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()

async function handleLogout(): Promise<void> {
  await auth.logout()
  await router.replace('/login')
}
</script>