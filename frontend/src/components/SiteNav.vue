<template>
  <header class="site-nav">
    <div class="site-nav-inner">
      <RouterLink :to="home" class="site-brand" @click="menuOpen = false">
        <span class="site-brand-mark">G</span>
        <span class="site-brand-text">
          毕业典礼
          <small>{{ subtitle }}</small>
        </span>
      </RouterLink>

      <nav class="site-links" aria-label="主导航">
        <RouterLink
          v-for="link in links"
          :key="link.to"
          :to="link.to"
          class="site-link"
        >
          {{ link.label }}
        </RouterLink>
      </nav>

      <div class="site-actions">
        <span class="site-user">{{ auth.user?.display_name }}</span>
        <button type="button" class="site-logout" @click="handleLogout">退出</button>
        <button
          type="button"
          class="site-menu-button"
          aria-label="打开菜单"
          :aria-expanded="menuOpen"
          @click="menuOpen = true"
        >
          <span />
          <span />
        </button>
      </div>
    </div>
  </header>

  <Teleport to="body">
    <div v-if="menuOpen" class="site-menu" role="dialog" aria-modal="true" aria-label="导航菜单">
      <div class="site-menu-top">
        <RouterLink :to="home" class="site-brand" @click="menuOpen = false">
          <span class="site-brand-mark">G</span>
          <span class="site-brand-text">
            毕业典礼
            <small>{{ subtitle }}</small>
          </span>
        </RouterLink>
        <button type="button" class="site-menu-close" aria-label="关闭菜单" @click="menuOpen = false">
          ×
        </button>
      </div>

      <nav class="site-menu-links">
        <RouterLink
          v-for="link in links"
          :key="link.to"
          :to="link.to"
          @click="menuOpen = false"
        >
          {{ link.label }}
        </RouterLink>
      </nav>

      <div class="site-menu-footer">
        <span>{{ auth.user?.display_name }}</span>
        <button type="button" @click="handleLogout">退出登录</button>
      </div>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import type { NavLink } from '../nav'
import { useAuthStore } from '../stores/auth'

const props = defineProps<{
  links: NavLink[]
  subtitle: string
  home: string
}>()

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const menuOpen = ref(false)

function restoreBody(): void {
  document.body.style.overflow = ''
}

watch(menuOpen, (open) => {
  document.body.style.overflow = open ? 'hidden' : ''
})

watch(
  () => route.fullPath,
  () => {
    menuOpen.value = false
  },
)

onBeforeUnmount(restoreBody)

async function handleLogout(): Promise<void> {
  menuOpen.value = false
  await auth.logout()
  await router.replace('/login')
}
</script>