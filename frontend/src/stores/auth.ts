import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as api from '../api'
import type { User } from '../types'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const loaded = ref(false)

  function hasSessionHint(): boolean {
    return document.cookie
      .split('; ')
      .some((cookie) => cookie.startsWith('gc_logged_in='))
  }

  function clearSessionHint(): void {
    document.cookie = 'gc_logged_in=; Max-Age=0; path=/'
  }

  async function fetchMe(): Promise<User | null> {
    if (loaded.value) return user.value
    if (!hasSessionHint()) {
      loaded.value = true
      user.value = null
      return null
    }
    try {
      user.value = await api.me()
    } catch {
      user.value = null
      clearSessionHint()
    } finally {
      loaded.value = true
    }
    return user.value
  }

  async function login(username: string, password: string): Promise<User> {
    const loggedIn = await api.login(username, password)
    user.value = loggedIn
    loaded.value = true
    return loggedIn
  }

  async function logout(): Promise<void> {
    try {
      await api.logout()
    } finally {
      clearSessionHint()
      user.value = null
      loaded.value = true
    }
  }

  return { user, loaded, fetchMe, login, logout }
})