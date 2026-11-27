<template>
  <div class="dashboard-page">
    <section class="section section-dark dashboard-hero">
      <div class="section-inner">
        <p class="eyebrow eyebrow-dark">Dashboard</p>
        <h1>数据总览</h1>
        <p class="hero-sub">签到、舞台队列与完成情况，每 5 秒自动刷新。</p>

        <div class="hero-metric">
          <strong>{{ stats?.total ?? '—' }}</strong>
          <span>总登记人数</span>
        </div>

        <div class="hero-actions">
          <RouterLink to="/admin/participants" class="pill pill-filled">参与者管理</RouterLink>
          <button type="button" class="pill pill-outline" @click="load">刷新数据</button>
        </div>
      </div>
    </section>

    <section class="section section-light">
      <div class="section-inner">
        <div class="tile-grid">
          <article v-for="tile in tiles" :key="tile.label" class="metric-tile">
            <span class="metric-label">{{ tile.label }}</span>
            <strong class="metric-value">{{ tile.value }}</strong>
            <span class="metric-note">{{ tile.note }}</span>
          </article>
        </div>
      </div>
    </section>

    <section class="section section-white">
      <div class="section-inner">
        <div class="two-col">
          <article class="editorial-block">
            <p class="eyebrow">On Stage</p>
            <h2>当前上台</h2>

            <template v-if="stage?.current">
              <div class="stage-person">
                <span class="stage-avatar">{{ stage.current.participant.name.slice(0, 1) }}</span>
                <div>
                  <strong>{{ stage.current.participant.name }}</strong>
                  <span class="mono">{{ stage.current.participant.code }}</span>
                </div>
              </div>
              <p class="meta-line">呼叫时间：{{ formatDateTime(stage.current.called_at) }}</p>
            </template>
            <p v-else class="empty-line">暂无人在台上</p>
          </article>

          <article class="editorial-block">
            <p class="eyebrow">Check-in Rate</p>
            <h2>签到进度</h2>
            <strong class="rate-big">{{ rate }}%</strong>
            <el-progress
              :percentage="rate"
              :stroke-width="8"
              :show-text="false"
              color="#0071e3"
            />
            <p class="meta-line">
              {{ stats?.checked_in ?? 0 }} / {{ stats?.total ?? 0 }} 人已签到
            </p>
            <p class="meta-line">数据截至 {{ formatDateTime(stats?.as_of) }}</p>
          </article>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getStageState, getStats } from '../../api'
import type { StageState, Stats } from '../../types'
import { formatDateTime } from '../../utils/format'
import { messageOf } from '../../utils/errors'

const stats = ref<Stats | null>(null)
const stage = ref<StageState | null>(null)
const loading = ref(false)
let timer: number | undefined

const rate = computed(() => {
  if (!stats.value || !stats.value.total) return 0
  return Math.round((stats.value.checked_in / stats.value.total) * 1000) / 10
})

const tiles = computed(() => [
  { label: '已签到', value: stats.value?.checked_in ?? '—', note: '完成入口签到' },
  { label: '未签到', value: stats.value?.not_checked_in ?? '—', note: '仍待签到' },
  { label: '等候上台', value: stats.value?.waiting ?? '—', note: '舞台队列中' },
  { label: '正在上台', value: stats.value?.on_stage ?? '—', note: '当前舞台状态' },
  { label: '已完成上台', value: stats.value?.completed ?? '—', note: '流程已结束' },
  { label: '签到率', value: `${rate.value}%`, note: '已签到占比' },
])

async function load(): Promise<void> {
  loading.value = true
  try {
    const [nextStats, nextStage] = await Promise.all([getStats(), getStageState()])
    stats.value = nextStats
    stage.value = nextStage
  } catch (err) {
    ElMessage.error(messageOf(err))
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  void load()
  timer = window.setInterval(() => void load(), 5000)
})

onBeforeUnmount(() => {
  if (timer) window.clearInterval(timer)
})
</script>