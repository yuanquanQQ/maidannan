<template>
  <div class="page">
    <div class="page-head">
      <div>
        <p class="eyebrow">Dashboard</p>
        <h1>数据总览</h1>
        <p class="page-sub">签到、舞台队列与完成情况，每 5 秒自动刷新。</p>
      </div>
      <el-button :loading="loading" @click="load">刷新数据</el-button>
    </div>

    <div class="stat-grid">
      <article class="stat-card stat-total">
        <span class="stat-label">总登记人数</span>
        <strong class="stat-value">{{ stats?.total ?? '—' }}</strong>
        <span class="stat-foot">全部参与者</span>
      </article>
      <article class="stat-card stat-checked">
        <span class="stat-label">已签到</span>
        <strong class="stat-value">{{ stats?.checked_in ?? '—' }}</strong>
        <span class="stat-foot">完成入口签到</span>
      </article>
      <article class="stat-card stat-missing">
        <span class="stat-label">未签到</span>
        <strong class="stat-value">{{ stats?.not_checked_in ?? '—' }}</strong>
        <span class="stat-foot">仍待签到</span>
      </article>
      <article class="stat-card stat-waiting">
        <span class="stat-label">等候上台</span>
        <strong class="stat-value">{{ stats?.waiting ?? '—' }}</strong>
        <span class="stat-foot">舞台队列中</span>
      </article>
      <article class="stat-card stat-live">
        <span class="stat-label">正在上台</span>
        <strong class="stat-value">{{ stats?.on_stage ?? '—' }}</strong>
        <span class="stat-foot">当前舞台状态</span>
      </article>
      <article class="stat-card stat-done">
        <span class="stat-label">已完成上台</span>
        <strong class="stat-value">{{ stats?.completed ?? '—' }}</strong>
        <span class="stat-foot">流程已结束</span>
      </article>
    </div>

    <div class="dashboard-grid">
      <section class="card current-overview">
        <div class="card-head">
          <div>
            <p class="eyebrow">On Stage</p>
            <h2>当前上台</h2>
          </div>
          <el-tag :type="stage?.current ? 'primary' : 'info'">
            {{ stage?.current ? '进行中' : '空闲' }}
          </el-tag>
        </div>

        <template v-if="stage?.current">
          <div class="current-person">
            <span class="current-avatar">{{ stage.current.participant.name.slice(0, 1) }}</span>
            <div>
              <strong>{{ stage.current.participant.name }}</strong>
              <span class="mono">{{ stage.current.participant.code }}</span>
            </div>
          </div>
          <p class="muted">呼叫时间：{{ formatDateTime(stage.current.called_at) }}</p>
        </template>
        <el-empty v-else description="暂无人在台上" :image-size="72" />
      </section>

      <section class="card rate-overview">
        <div class="card-head">
          <div>
            <p class="eyebrow">Check-in Rate</p>
            <h2>签到进度</h2>
          </div>
          <strong class="rate-number">{{ rate }}%</strong>
        </div>
        <el-progress
          :percentage="rate"
          :stroke-width="14"
          :show-text="false"
          color="#2563eb"
        />
        <div class="rate-meta">
          <span>{{ stats?.checked_in ?? 0 }} / {{ stats?.total ?? 0 }} 人已签到</span>
          <span>数据截至 {{ formatDateTime(stats?.as_of) }}</span>
        </div>
        <div class="rate-actions">
          <RouterLink to="/admin/participants" class="text-link">查看参与者列表 →</RouterLink>
        </div>
      </section>
    </div>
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