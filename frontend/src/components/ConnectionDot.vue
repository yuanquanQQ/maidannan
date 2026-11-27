<template>
  <span class="connection" :class="`connection-${status}`">
    <span class="connection-dot" />
    {{ label }}
  </span>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ status: 'connected' | 'reconnecting' | 'offline' }>()

const label = computed(() => {
  if (props.status === 'connected') return '已连接'
  if (props.status === 'reconnecting') return '重连中'
  return '未连接'
})
</script>