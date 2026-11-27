import { onBeforeUnmount, onMounted, ref } from 'vue'
import { getStageState } from '../api'
import type { CurrentOnStage, StageState } from '../types'

export function useStageStream() {
  const current = ref<CurrentOnStage | null>(null)
  const waitingCount = ref(0)
  const completedCount = ref(0)
  const connection = ref<'connected' | 'reconnecting' | 'offline'>('offline')

  let source: EventSource | null = null
  let pollTimer: number | undefined

  function apply(state: StageState): void {
    current.value = state.current
    waitingCount.value = state.waiting_count
    completedCount.value = state.completed_count
  }

  async function refresh(): Promise<void> {
    try {
      apply(await getStageState())
    } catch {
      if (connection.value === 'connected') {
        connection.value = 'reconnecting'
      }
    }
  }

  function connect(): void {
    if (typeof EventSource === 'undefined') {
      connection.value = 'offline'
      return
    }

    if (source) source.close()
    source = new EventSource('/api/v1/events/stream')

    source.onopen = () => {
      connection.value = 'connected'
      void refresh()
    }
    source.onerror = () => {
      connection.value = 'reconnecting'
    }
    source.addEventListener('stage.snapshot', (event) => {
      try {
        apply(JSON.parse((event as MessageEvent).data) as StageState)
        connection.value = 'connected'
      } catch {
        // Ignore malformed event; polling will correct it.
      }
    })
    source.addEventListener('stage.updated', (event) => {
      try {
        apply(JSON.parse((event as MessageEvent).data) as StageState)
        connection.value = 'connected'
      } catch {
        // Ignore malformed event; polling will correct it.
      }
    })
  }

  function onVisibilityChange(): void {
    if (!document.hidden) void refresh()
  }

  onMounted(() => {
    void refresh()
    connect()
    pollTimer = window.setInterval(() => void refresh(), 5000)
    document.addEventListener('visibilitychange', onVisibilityChange)
  })

  onBeforeUnmount(() => {
    if (source) {
      source.close()
      source = null
    }
    if (pollTimer) {
      window.clearInterval(pollTimer)
      pollTimer = undefined
    }
    document.removeEventListener('visibilitychange', onVisibilityChange)
  })

  return { current, waitingCount, completedCount, connection, refresh }
}