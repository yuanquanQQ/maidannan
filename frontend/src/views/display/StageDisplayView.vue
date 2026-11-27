<template>
  <div class="display-page">
    <header class="display-top">
      <div class="display-event">
        <span class="display-mark">G</span>
        <div>
          <strong>2026 届毕业典礼</strong>
          <small>Graduation Ceremony · Stage</small>
        </div>
      </div>
      <time class="display-clock">{{ clock }}</time>
    </header>

    <main class="display-center">
      <template v-if="current">
        <p class="display-eyebrow">正在上台 · NOW ON STAGE</p>
        <h1 class="display-name">{{ current.participant.name }}</h1>
        <p class="display-code">{{ current.participant.code }}</p>
      </template>
      <template v-else>
        <p class="display-eyebrow">请稍候 · PLEASE WAIT</p>
        <h1 class="display-idle">等待下一位参与者</h1>
        <p class="display-sub">Waiting for the next graduate</p>
      </template>
    </main>

    <footer class="display-bottom">
      <div class="display-stat">
        <span>已完成</span>
        <strong>{{ completedCount }}</strong>
      </div>
      <div class="display-stat">
        <span>等候中</span>
        <strong>{{ waitingCount }}</strong>
      </div>
      <div class="display-status">
        <ConnectionDot :status="connection" />
        <button type="button" class="fullscreen-btn" @click="toggleFullscreen">
          全屏
        </button>
      </div>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import ConnectionDot from '../../components/ConnectionDot.vue'
import { useStageStream } from '../../composables/useStageStream'
import { nowClock } from '../../utils/format'

const { current, waitingCount, completedCount, connection } = useStageStream()

const clock = ref(nowClock())
let clockTimer: number | undefined
let wakeLock: { release: () => Promise<void> } | null = null

async function toggleFullscreen(): Promise<void> {
  if (!document.fullscreenElement) {
    try {
      await document.documentElement.requestFullscreen()
    } catch {
      // Some TV browsers do not support the Fullscreen API.
    }
    try {
      const wakeLockApi = (
        navigator as Navigator & {
          wakeLock?: { request: (type: 'screen') => Promise<{ release: () => Promise<void> }> }
        }
      ).wakeLock
      if (wakeLockApi) {
        wakeLock = await wakeLockApi.request('screen')
      }
    } catch {
      // Wake Lock is optional and may require a secure context.
    }
  } else {
    try {
      await document.exitFullscreen()
    } catch {
      // Ignore.
    }
    if (wakeLock) {
      await wakeLock.release()
      wakeLock = null
    }
  }
}

onMounted(() => {
  clockTimer = window.setInterval(() => {
    clock.value = nowClock()
  }, 1000)
})

onBeforeUnmount(() => {
  if (clockTimer) window.clearInterval(clockTimer)
  if (wakeLock) void wakeLock.release()
})
</script>