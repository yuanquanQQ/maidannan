import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/LoginView.vue'),
  },
  {
    path: '/admin',
    component: () => import('../layouts/AdminLayout.vue'),
    meta: { requiresAuth: true, roles: ['admin'] },
    children: [
      { path: '', redirect: '/admin/dashboard' },
      {
        path: 'dashboard',
        name: 'admin-dashboard',
        component: () => import('../views/admin/DashboardView.vue'),
      },
      {
        path: 'participants',
        name: 'admin-participants',
        component: () => import('../views/admin/ParticipantsView.vue'),
      },
    ],
  },
  {
    path: '/scan',
    name: 'scan',
    component: () => import('../views/staff/EntryScanView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/stage',
    name: 'stage',
    component: () => import('../views/staff/StageView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/display',
    name: 'display',
    component: () => import('../views/display/StageDisplayView.vue'),
    meta: { requiresAuth: true },
  },
  { path: '/', redirect: '/login' },
  { path: '/:pathMatch(.*)*', redirect: '/login' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.loaded) {
    await auth.fetchMe()
  }

  if (to.meta.requiresAuth && !auth.user) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }

  const roles = to.meta.roles as string[] | undefined
  if (roles && auth.user && !roles.includes(auth.user.role)) {
    return auth.user.role === 'admin' ? '/admin/dashboard' : '/scan'
  }

  if (to.path === '/login' && auth.user) {
    return auth.user.role === 'admin' ? '/admin/dashboard' : '/scan'
  }

  return true
})

export default router