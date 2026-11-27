export type Role = 'admin' | 'staff'

export interface User {
  id: string
  username: string
  display_name: string
  role: Role
}

export interface Participant {
  id: string
  code: string
  name: string
  email: string
  checked_in: boolean
  checked_in_at?: string | null
  checked_in_by?: string | null
  stage_status?: string | null
}

export interface ParticipantList {
  items: Participant[]
  total: number
  page: number
  page_size: number
}

export interface ParticipantBrief {
  id: string
  code: string
  name: string
}

export interface CheckInInfo {
  checked_in_at: string
  operator_name: string
}

export interface StageInfo {
  status: string
  position?: number | null
  queue_no: number
}

export interface LookupResult {
  participant: ParticipantBrief
  checked_in: boolean
  check_in?: CheckInInfo | null
  stage?: StageInfo | null
}

export interface CheckInResult {
  id: string
  participant: ParticipantBrief
  checked_in_at: string
  operator: { id: string; display_name: string }
  source: string
}

export interface StageEntry {
  id: string
  queue_no: number
  status: string
  position?: number | null
  queued_at: string
  called_at?: string | null
  completed_at?: string | null
}

export interface StageQueueItem {
  entry: StageEntry
  participant: ParticipantBrief
}

export interface CurrentOnStage {
  entry_id: string
  participant: ParticipantBrief
  called_at?: string | null
}

export interface StageQueueResponse {
  version: number
  current: CurrentOnStage | null
  waiting: StageQueueItem[]
  waiting_count: number
  completed_count: number
}

export interface StageState {
  version: number
  current: CurrentOnStage | null
  waiting_count: number
  completed_count: number
}

export interface Stats {
  total: number
  checked_in: number
  not_checked_in: number
  waiting: number
  on_stage: number
  completed: number
  as_of: string
}

export interface CallNextResult {
  current: CurrentOnStage | null
  waiting_count: number
}

export interface CompleteResult {
  entry_id: string
  status: string
  completed_at?: string | null
  participant: ParticipantBrief
}

export interface ApiError {
  code: string
  message: string
  details?: unknown
  request_id?: string
}