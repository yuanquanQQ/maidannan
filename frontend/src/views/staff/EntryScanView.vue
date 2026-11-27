<template>
  <div class="staff-page">
    <StaffHeader />

    <main class="staff-main">
      <div class="page-head">
        <div>
          <p class="eyebrow">Entry Counter</p>
          <h1>入口签到</h1>
          <p class="page-sub">输入参与者编号，确认后记录签到时间与操作人。</p>
        </div>
      </div>

      <el-alert
        v-if="!cameraSupported"
        title="当前是 HTTP 访问，浏览器禁止调用摄像头；请使用手动输入。HTTPS 下会自动启用扫码。"
        type="warning"
        show-icon
        :closable="false"
        class="notice-alert"
      />

      <section class="card scan-card">
        <div class="segmented">
          <button
            type="button"
            :class="['segmented-btn', { active: mode === 'manual' }]"
            @click="mode = 'manual'"
          >
            手动输入
          </button>
          <button
            type="button"
            :class="['segmented-btn', { active: mode === 'camera' }]"
            :disabled="!cameraSupported"
            @click="mode = 'camera'"
          >
            摄像头扫码
          </button>
        </div>

        <div v-if="mode === 'manual'" class="manual-row">
          <el-input
            v-model="manualCode"
            size="large"
            clearable
            placeholder="输入参与者编号，例如 G2026-0001"
            autocapitalize="characters"
            inputmode="text"
            @keyup.enter="lookupManual"
          />
          <el-button
            type="primary"
            size="large"
            :loading="looking"
            @click="lookupManual"
          >
            查询
          </el-button>
        </div>

        <div v-else class="camera-box">
          <div v-if="!scannerActive" class="camera-start">
            <el-button type="primary" size="large" @click="startCamera">
              开启摄像头
            </el-button>
            <p class="muted">首次使用需要允许摄像头权限；请对准参与者二维码。</p>
          </div>
          <template v-else>
            <QrScanner
              :active="scannerActive"
              @decoded="onDecoded"
              @error="onCameraError"
            />
            <el-button text @click="scannerActive = false">关闭摄像头</el-button>
          </template>
        </div>
      </section>

      <el-alert
        v-if="error"
        :title="error"
        type="error"
        show-icon
        :closable="false"
        class="notice-alert"
      />

      <section v-if="result" class="card result-card" :class="resultClass">
        <div class="result-head">
          <div class="result-person">
            <span class="result-avatar">{{ result.participant.name.slice(0, 1) }}</span>
            <div>
              <p class="eyebrow">Participant</p>
              <h2>{{ result.participant.name }}</h2>
              <span class="mono">{{ result.participant.code }}</span>
            </div>
          </div>
          <el-tag :type="result.checked_in ? 'success' : 'warning'" size="large">
            {{ result.checked_in ? '已签到' : '待签到' }}
          </el-tag>
        </div>

        <div v-if="result.checked_in" class="status-banner status-ok">
          <strong>该参与者已完成签到</strong>
          <span>
            签到时间：{{ formatDateTime(result.check_in?.checked_in_at) }}
            · 操作人：{{ result.check_in?.operator_name || '—' }}
          </span>
        </div>

        <div v-else class="status-banner status-pending">
          <strong>确认后将为该参与者记录签到</strong>
          <span>签到时间与当前工作人员会写入审计记录，不可重复签到。</span>
        </div>

        <div v-if="result.stage" class="stage-line">
          <span>舞台状态</span>
          <el-tag :type="stageTagType(result.stage.status)">
            {{ stageLabel(result.stage.status) }}
          </el-tag>
          <span v-if="result.stage.position" class="muted">
            队列第 {{ result.stage.position }} 位
          </span>
        </div>

        <div class="result-actions">
          <el-button
            v-if="!result.checked_in"
            type="primary"
            size="large"
            class="confirm-btn"
            :loading="confirming"
            @click="confirmCheckIn"
          >
            确认签到
          </el-button>
          <el-button size="large" @click="reset">继续下一位</el-button>
        </div>
      </section>

      <section v-else class="empty-hint">
        <div class="empty-icon">⌁</div>
        <p>输入编号或扫码后，参与者资料会显示在这里。</p>
      </section>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import * as api from '../../api'
import type { LookupResult } from '../../types'
import QrScanner from '../../components/QrScanner.vue'
import StaffHeader from '../../components/StaffHeader.vue'
import { formatDateTime, stageLabel, stageTagType } from '../../utils/format'
import { codeOf, messageOf } from '../../utils/errors'

const cameraSupported = Boolean(
  window.isSecureContext && navigator.mediaDevices?.getUserMedia,
)

const mode = ref<'manual' | 'camera'>('manual')
const manualCode = ref('')
const looking = ref(false)
const confirming = ref(false)
const scannerActive = ref(false)
const result = ref<LookupResult | null>(null)
const error = ref('')
const source = ref<'qr' | 'manual'>('manual')
let successTimer: number | undefined

const resultClass = computed(() => ({
  'result-success': Boolean(result.value?.checked_in),
}))

async function lookupManual(): Promise<void> {
  const code = manualCode.value.trim().toUpperCase()
  if (!code) {
    error.value = '请输入参与者编号'
    return
  }
  looking.value = true
  error.value = ''
  try {
    result.value = await api.lookup({ code })
    source.value = 'manual'
  } catch (err) {
    result.value = null
    error.value = messageOf(err)
  } finally {
    looking.value = false
  }
}

async function lookupToken(text: string): Promise<void> {
  looking.value = true
  error.value = ''
  try {
    result.value = await api.lookup({ qr_token: text })
    source.value = 'qr'
  } catch (err) {
    result.value = null
    error.value = messageOf(err)
  } finally {
    looking.value = false
  }
}

function startCamera(): void {
  if (!cameraSupported) {
    error.value = '当前 HTTP 环境无法调用摄像头，请使用手动输入。'
    return
  }
  mode.value = 'camera'
  scannerActive.value = true
}

function onDecoded(text: string): void {
  scannerActive.value = false
  void lookupToken(text)
}

function onCameraError(message: string): void {
  scannerActive.value = false
  error.value = message
}

async function confirmCheckIn(): Promise<void> {
  if (!result.value || result.value.checked_in || confirming.value) return
  confirming.value = true
  error.value = ''
  try {
    const data = await api.checkIn({
      participant_id: result.value.participant.id,
      source: source.value,
    })
    result.value = {
      ...result.value,
      checked_in: true,
      check_in: {
        checked_in_at: data.checked_in_at,
        operator_name: data.operator.display_name,
      },
    }
    ElMessage.success('签到成功')
    successTimer = window.setTimeout(reset, 2500)
  } catch (err) {
    error.value = messageOf(err)
    ElMessage.error(error.value)
    if (codeOf(err) === 'ALREADY_CHECKED_IN' && result.value) {
      try {
        result.value = await api.lookup({ code: result.value.participant.code })
      } catch {
        // Keep the original result; the next manual lookup will reconcile.
      }
    }
  } finally {
    confirming.value = false
  }
}

function reset(): void {
  if (successTimer) {
    window.clearTimeout(successTimer)
    successTimer = undefined
  }
  result.value = null
  error.value = ''
  manualCode.value = ''
  scannerActive.value = false
  mode.value = 'manual'
  source.value = 'manual'
}
</script>