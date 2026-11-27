const DATE_TIME_FORMATTER = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai',
  hour12: false,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
})

const TIME_FORMATTER = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai',
  hour12: false,
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
})

export function formatDateTime(value?: string | null): string {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return DATE_TIME_FORMATTER.format(date)
}

export function formatTime(value?: string | null): string {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return TIME_FORMATTER.format(date)
}

export function nowClock(): string {
  return TIME_FORMATTER.format(new Date())
}

export function stageLabel(status?: string | null): string {
  switch (status) {
    case 'waiting':
      return '等候中'
    case 'on_stage':
      return '正在上台'
    case 'completed':
      return '已完成'
    default:
      return '未入队'
  }
}

export function stageTagType(status?: string | null): 'info' | 'warning' | 'success' | 'primary' {
  switch (status) {
    case 'waiting':
      return 'warning'
    case 'on_stage':
      return 'primary'
    case 'completed':
      return 'success'
    default:
      return 'info'
  }
}

export function checkinLabel(checkedIn: boolean): string {
  return checkedIn ? '已签到' : '未签到'
}