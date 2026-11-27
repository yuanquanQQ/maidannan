<template>
  <div :id="elementId" ref="readerRef" class="qr-reader" />
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Html5Qrcode } from 'html5-qrcode'

const props = defineProps<{ active: boolean }>()
const emit = defineEmits<{
  (event: 'decoded', value: string): void
  (event: 'error', message: string): void
}>()

const elementId = `qr-reader-${Math.random().toString(36).slice(2)}`
const readerRef = ref<HTMLElement | null>(null)
let scanner: Html5Qrcode | null = null
let starting = false

function describeCameraError(error: unknown): string {
  const name = (error as { name?: string } | null)?.name
  if (name === 'NotAllowedError') {
    return '摄像头权限被拒绝，请在浏览器设置中允许，或改用手动输入。'
  }
  if (name === 'NotFoundError') {
    return '没有找到可用摄像头，请改用手动输入。'
  }
  if (name === 'NotReadableError') {
    return '摄像头被其他应用占用，请关闭其他应用后重试。'
  }
  return '摄像头启动失败，请检查 HTTPS 和浏览器权限，或改用手动输入。'
}

async function start(): Promise<void> {
  if (!props.active || scanner || starting) return
  starting = true
  try {
    scanner = new Html5Qrcode(elementId)
    await scanner.start(
      { facingMode: 'environment' },
      { fps: 10, qrbox: { width: 250, height: 250 }, aspectRatio: 1 },
      (decodedText) => emit('decoded', decodedText),
      () => {
        // A single failed frame is normal; do not spam the user.
      },
    )
  } catch (error) {
    scanner = null
    emit('error', describeCameraError(error))
  } finally {
    starting = false
  }
}

async function stop(): Promise<void> {
  const current = scanner
  scanner = null
  if (!current) return
  try {
    await current.stop()
    current.clear()
  } catch {
    // Camera may already be stopped / released.
  }
}

watch(
  () => props.active,
  (active) => {
    if (active) {
      void start()
    } else {
      void stop()
    }
  },
)

onMounted(() => {
  if (props.active) void start()
})

onBeforeUnmount(() => {
  void stop()
})
</script>