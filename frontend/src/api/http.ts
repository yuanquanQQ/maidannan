import axios from 'axios'
import type { ApiError } from '../types'

export const http = axios.create({
  baseURL: '/api/v1',
  withCredentials: true,
  timeout: 12000,
})

const CODE_MESSAGES: Record<string, string> = {
  AUTH_REQUIRED: '请重新登录',
  AUTH_INVALID_CREDENTIALS: '账号或密码错误',
  FORBIDDEN: '没有权限执行此操作',
  PARTICIPANT_NOT_FOUND: '找不到该参与者',
  PARTICIPANT_CODE_EXISTS: '编号已被使用',
  PARTICIPANT_LOCKED: '该参与者已签到，编号不可修改',
  INVALID_QR_FORMAT: '无效二维码，请使用系统生成的码',
  ALREADY_CHECKED_IN: '该参与者已经签到',
  NOT_CHECKED_IN: '该参与者尚未签到，不能加入舞台队列',
  ALREADY_QUEUED: '该参与者已在等候队列',
  ALREADY_ON_STAGE: '该参与者正在上台',
  ALREADY_COMPLETED: '该参与者已完成上台',
  STAGE_BUSY: '当前已有人在上台，请先确认完成',
  QUEUE_EMPTY: '等候队列为空',
  NOT_ON_STAGE: '该参与者当前不在台上',
  STAGE_ENTRY_NOT_FOUND: '找不到舞台记录',
  DB_BUSY: '系统繁忙，请稍后重试',
  VALIDATION_ERROR: '请检查输入内容',
  NETWORK_ERROR: '网络异常，请检查连接后重试',
}

export function toApiError(error: unknown): ApiError {
  if (axios.isAxiosError(error)) {
    const payload = error.response?.data as { error?: ApiError } | undefined
    if (payload?.error) {
      return payload.error
    }
    if (!error.response) {
      return { code: 'NETWORK_ERROR', message: CODE_MESSAGES.NETWORK_ERROR }
    }
    return {
      code: 'HTTP_ERROR',
      message: `请求失败（${error.response.status}）`,
    }
  }
  if (typeof error === 'object' && error !== null && 'code' in error && 'message' in error) {
    return error as ApiError
  }
  return { code: 'UNKNOWN', message: '操作失败，请重试' }
}

export function errorMessage(error: unknown): string {
  const apiError = toApiError(error)
  return apiError.message || CODE_MESSAGES[apiError.code] || '操作失败，请重试'
}

http.interceptors.response.use(
  (response) => response,
  (error) => Promise.reject(toApiError(error)),
)