<template>
  <div class="admin-page">
    <section class="section section-light">
      <div class="section-inner-wide">
        <div class="section-head">
          <div>
            <p class="eyebrow">Participants</p>
            <h1>参与者管理</h1>
            <p class="section-sub">新增、编辑、查询参与者，并生成专属二维码。</p>
          </div>
          <el-button type="primary" @click="openCreate">新增参与者</el-button>
        </div>

        <div class="filter-row">
          <el-input
            v-model="filters.q"
            clearable
            placeholder="搜索姓名 / 编号 / 邮箱"
            class="filter-search"
            @keyup.enter="search"
            @clear="search"
          />
          <el-select
            v-model="filters.status"
            clearable
            placeholder="全部状态"
            class="filter-status"
            @change="search"
          >
            <el-option
              v-for="option in statusOptions"
              :key="option.value"
              :label="option.label"
              :value="option.value"
            />
          </el-select>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button @click="reset">重置</el-button>
        </div>

        <div class="table-wrap">
          <div class="table-meta">
            <span>共 {{ total }} 人</span>
            <span>表格可上下滚动</span>
          </div>
          <el-table v-loading="loading" :data="items" :max-height="tableMaxHeight">
            <el-table-column prop="code" label="编号" width="120">
              <template #default="{ row }">
                <span class="mono strong">{{ row.code }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="name" label="姓名" min-width="100" />
            <el-table-column prop="email" label="邮箱" min-width="180" />
            <el-table-column label="签到状态" width="170">
              <template #default="{ row }">
                <el-tag :type="row.checked_in ? 'success' : 'info'">
                  {{ row.checked_in ? '已签到' : '未签到' }}
                </el-tag>
                <div v-if="row.checked_in" class="cell-sub">
                  {{ formatDateTime(row.checked_in_at) }}
                  <br />
                  {{ row.checked_in_by || '—' }}
                </div>
              </template>
            </el-table-column>
            <el-table-column label="舞台状态" width="100">
              <template #default="{ row }">
                <el-tag :type="stageTagType(row.stage_status)">
                  {{ stageLabel(row.stage_status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="130" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
                <el-button link type="primary" @click="openQr(row)">二维码</el-button>
              </template>
            </el-table-column>
          </el-table>

          <el-empty v-if="!loading && items.length === 0" description="暂无参与者" />
        </div>

        <div class="pagination">
          <el-pagination
            v-model:current-page="page"
            v-model:page-size="pageSize"
            :total="total"
            :page-sizes="[10, 20, 50, 100]"
            layout="total, sizes, prev, pager, next"
            @current-change="load"
            @size-change="handleSizeChange"
          />
        </div>
      </div>
    </section>

    <el-dialog
      v-model="dialogVisible"
      :title="editing ? '编辑参与者' : '新增参与者'"
      width="520px"
      :close-on-click-modal="false"
    >
      <el-form label-position="top">
        <el-form-item label="姓名" required>
          <el-input v-model="form.name" maxlength="100" placeholder="例如：张三" />
        </el-form-item>
        <el-form-item label="邮箱" required>
          <el-input v-model="form.email" placeholder="例如：zhangsan@example.com" />
        </el-form-item>
        <el-form-item label="唯一编号">
          <el-input
            v-model="form.code"
            :disabled="editing && form.checked_in"
            placeholder="留空自动生成，例如 G2026-0001"
          />
          <p class="form-hint">
            已签到的参与者不能修改编号；二维码 Token 与编号独立。
          </p>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="qrVisible" title="参与者二维码" width="420px">
      <div v-if="qrParticipant" class="qr-print-area">
        <div class="qr-person">
          <strong>{{ qrParticipant.name }}</strong>
          <span class="mono">{{ qrParticipant.code }}</span>
        </div>
        <img :src="qrSrc" :alt="`${qrParticipant.name} 的二维码`" class="qr-image" />
        <p class="qr-tip">请使用系统扫码页扫描；HTTP 下请手动输入编号。</p>
      </div>
      <template #footer>
        <a :href="qrSrc" :download="`qr-${qrParticipant?.code || 'participant'}.png`">
          <el-button>下载 PNG</el-button>
        </a>
        <el-button type="primary" @click="printQr">打印</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import * as api from '../../api'
import type { Participant } from '../../types'
import { formatDateTime, stageLabel, stageTagType } from '../../utils/format'
import { messageOf } from '../../utils/errors'

const statusOptions = [
  { label: '未签到', value: 'not_checked_in' },
  { label: '已签到', value: 'checked_in' },
  { label: '等候中', value: 'waiting' },
  { label: '正在上台', value: 'on_stage' },
  { label: '已完成', value: 'completed' },
]

const filters = reactive({ q: '', status: '' })
const items = ref<Participant[]>([])
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const loading = ref(false)
const tableMaxHeight = ref(560)

const dialogVisible = ref(false)
const editing = ref(false)
const saving = ref(false)
const form = reactive({
  id: '',
  name: '',
  email: '',
  code: '',
  checked_in: false,
})

const qrVisible = ref(false)
const qrParticipant = ref<Participant | null>(null)
const qrSrc = computed(() =>
  qrParticipant.value ? api.qrUrl(qrParticipant.value.id) : '',
)

async function load(): Promise<void> {
  loading.value = true
  try {
    const data = await api.getParticipants({
      q: filters.q.trim() || undefined,
      status: filters.status || undefined,
      page: page.value,
      page_size: pageSize.value,
    })
    items.value = data.items
    total.value = data.total
  } catch (err) {
    ElMessage.error(messageOf(err))
  } finally {
    loading.value = false
  }
}

function search(): void {
  page.value = 1
  void load()
}

function reset(): void {
  filters.q = ''
  filters.status = ''
  page.value = 1
  void load()
}

function handleSizeChange(): void {
  page.value = 1
  void load()
}

function openCreate(): void {
  editing.value = false
  form.id = ''
  form.name = ''
  form.email = ''
  form.code = ''
  form.checked_in = false
  dialogVisible.value = true
}

function openEdit(row: Participant): void {
  editing.value = true
  form.id = row.id
  form.name = row.name
  form.email = row.email
  form.code = row.code
  form.checked_in = row.checked_in
  dialogVisible.value = true
}

async function save(): Promise<void> {
  if (!form.name.trim() || !form.email.trim()) {
    ElMessage.warning('请填写姓名和邮箱')
    return
  }

  saving.value = true
  try {
    if (editing.value) {
      await api.updateParticipant(form.id, {
        name: form.name.trim(),
        email: form.email.trim(),
        ...(form.code.trim() ? { code: form.code.trim().toUpperCase() } : {}),
      })
      ElMessage.success('参与者已更新')
    } else {
      await api.createParticipant({
        name: form.name.trim(),
        email: form.email.trim(),
        ...(form.code.trim() ? { code: form.code.trim().toUpperCase() } : {}),
      })
      ElMessage.success('参与者已创建')
    }
    dialogVisible.value = false
    await load()
  } catch (err) {
    ElMessage.error(messageOf(err))
  } finally {
    saving.value = false
  }
}

function openQr(row: Participant): void {
  qrParticipant.value = row
  qrVisible.value = true
}

function printQr(): void {
  window.print()
}

function syncTableHeight(): void {
  tableMaxHeight.value = Math.max(320, Math.min(600, window.innerHeight - 360))
}

onMounted(() => {
  syncTableHeight()
  window.addEventListener('resize', syncTableHeight)
  void load()
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', syncTableHeight)
})
</script>