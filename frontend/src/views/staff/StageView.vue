<template>
  <div class="staff-page">
    <StaffHeader />

    <main class="staff-main">
      <div class="page-head">
        <div>
          <p class="eyebrow">Stage Counter</p>
          <h1>舞台工作台</h1>
          <p class="page-sub">已签到参与者加入队列；呼叫下一位后，舞台显示页会自动更新。</p>
        </div>
      </div>

      <section class="current-card" :class="{ 'current-live': current }">
        <template v-if="current">
          <div class="current-topline">
            <span class="live-pill"><span class="live-dot" /> 正在上台</span>
            <span class="muted">呼叫于 {{ formatTime(current?.called_at) }}</span>
          </div>
          <h2 class="current-name">{{ current?.participant.name }}</h2>
          <p class="current-code mono">{{ current?.participant.code }}</p>
          <el-button
            type="primary"
            size="large"
            class="current-complete-btn"
            :loading="completing"
            @click="completeCurrent"
          >
            确认完成上台
          </el-button>
        </template>
        <template v-else>
          <span class="eyebrow">Stage Idle</span>
          <h2 class="current-name current-idle">舞台空闲</h2>
          <p class="muted">点击“呼叫下一位”开始下一位参与者的上台流程。</p>
          <el-button
            type="primary"
            size="large"
            class="current-complete-btn"
            :disabled="queue.waiting_count === 0"
            :loading="calling"
            @click="callNext"
          >
            呼叫下一位（{{ queue.waiting_count }}）
          </el-button>
        </template>
      </section>

      <section class="card queue-action">
        <div class="action-head">
          <div>
            <p class="eyebrow">Queue</p>
            <h2>加入舞台队列</h2>
          </div>
          <span class="muted">只允许已签到参与者</span>
        </div>

        <div class="manual-row">
          <el-input
            v-model="code"
            size="large"
            clearable
            placeholder="输入参与者编号，例如 G2026-0001"
            autocapitalize="characters"
            inputmode="text"
            @keyup.enter="queueByCode"
          />
          <el-button
            type="primary"
            size="large"
            :loading="queueing"
            @click="queueByCode"
          >
            加入队列
          </el-button>
        </div>

        <div v-if="cameraSupported" class="action-secondary">
          <el-button size="large" @click="startCamera">扫码加入</el-button>
        </div>

        <el-alert
          v-if="!cameraSupported"
          title="HTTP 访问下摄像头不可用，请使用编号加入队列。"
          type="info"
          show-icon
          :closable="false"
          class="inline-alert"
        />

        <QrScanner
          v-if="scannerActive"
          :active="scannerActive"
          @decoded="queueByToken"
          @error="onCameraError"
        />
      </section>

      <section class="card queue-card">
        <div class="card-head">
          <div>
            <p class="eyebrow">Waiting List</p>
            <h2>等候队列</h2>
          </div>
          <span class="queue-count">{{ queue.waiting_count }} 人</span>
        </div>

        <div v-if="queue.waiting.length" class="queue-list">
          <div
            v-for="(item, index) in queue.waiting"
            :key="item.entry.id"
            class="queue-row"
          >
            <span class="queue-index">{{ index + 1 }}</span>
            <div class="queue-person">
              <strong>{{ item.participant.name }}</strong>
              <span class="mono">{{ item.participant.code }}</span>
            </div>
            <span class="queue-time">{{ formatTime(item.entry.queued_at) }}</span>
          </div>
        </div>
        <el-empty v-else description="暂无等候者" :image-size="72" />
      </section>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import * as api from '../../api'
import type { StageQueueResponse } from '../../types'
import QrScanner from '../../components/QrScanner.vue'
import StaffHeader from '../../components/StaffHeader.vue'
import { formatTime } from '../../utils/format'
import { messageOf } from '../../utils/errors'

const cameraSupported = Boolean(
  window.isSecureContext && navigator.mediaDevices?.getUserMedia,
)

const queue = ref<StageQueueResponse>({
  version: 0,
  current: null,
  waiting: [],
  waiting_count: 0,
  completed_count: 0,
})
const current = computed(() => queue.value.current)
const code = ref('')
const queueing = ref(false)
const calling = ref(false)
const completing = ref(false)
const scannerActive = ref(false)
let timer: number | undefined

async function refresh(silent = true): Promise<void> {
  try {
    queue.value = await api.getStageQueue()
  } catch (err) {
    if (!silent) ElMessage.error(messageOf(err))
  }
}

async function enqueue(participantId: string, participantName: string): Promise<void> {
  await api.addToStageQueue(participantId)
  ElMessage.success(`${participantName} 已加入舞台队列`)
  code.value = ''
  await refresh(false)
}

async function queueByCode(): Promise<void> {
  const value = code.value.trim().toUpperCase()
  if (!value) {
    ElMessage.warning('请输入参与者编号')
    return
  }
  queueing.value = true
  try {
    const result = await api.lookup({ code: value })
    if (!result.checked_in) {
      ElMessage.warning('该参与者尚未签到，请先到入口完成签到')
      return
    }
    await enqueue(result.participant.id, result.participant.name)
  } catch (err) {
    ElMessage.error(messageOf(err))
  } finally {
    queueing.value = false
  }
}

async function queueByToken(text: string): Promise<void> {
  scannerActive.value = false
  queueing.value = true
  try {
    const result = await api.lookup({ qr_token: text })
    if (!result.checked_in) {
      ElMessage.warning('该参与者尚未签到，请先到入口完成签到')
      return
    }
    await enqueue(result.participant.id, result.participant.name)
  } catch (err) {
    ElMessage.error(messageOf(err))
  } finally {
    queueing.value = false
  }
}

function startCamera(): void {
  if (!cameraSupported) {
    ElMessage.warning('当前 HTTP 环境无法调用摄像头，请使用编号加入队列')
    return
  }
  scannerActive.value = true
}

function onCameraError(message: string): void {
  scannerActive.value = false
  ElMessage.error(message)
}

async function callNext(): Promise<void> {
  if (current.value || queue.value.waiting_count === 0 || calling.value) return
  calling.value = true
  try {
    const result = await api.callNext()
    if (result.current) {
      ElMessage.success(`已呼叫 ${result.current.participant.name}`)
    }
    await refresh(false)
  } catch (err) {
    ElMessage.error(messageOf(err))
    await refresh(false)
  } finally {
    calling.value = false
  }
}

async function completeCurrent(): Promise<void> {
  const entry = current.value
  if (!entry || completing.value) return
  completing.value = true
  try {
    await api.completeEntry(entry.entry_id)
    ElMessage.success(`${entry.participant.name} 已完成上台`)
    await refresh(false)
  } catch (err) {
    ElMessage.error(messageOf(err))
    await refresh(false)
  } finally {
    completing.value = false
  }
}

onMounted(() => {
  void refresh(false)
  timer = window.setInterval(() => void refresh(true), 3000)
})

onBeforeUnmount(() => {
  if (timer) window.clearInterval(timer)
  scannerActive.value = false
})
</script>