export interface NavLink {
  to: string
  label: string
}

export const adminLinks: NavLink[] = [
  { to: '/admin/dashboard', label: '数据总览' },
  { to: '/admin/participants', label: '参与者管理' },
  { to: '/display', label: '舞台显示' },
]

export const staffLinks: NavLink[] = [
  { to: '/scan', label: '入口签到' },
  { to: '/stage', label: '舞台工作台' },
  { to: '/display', label: '舞台显示' },
]