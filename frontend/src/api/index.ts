import { http } from './http'
import type {
  CallNextResult,
  CheckInResult,
  CompleteResult,
  LookupResult,
  Participant,
  ParticipantList,
  StageQueueResponse,
  StageState,
  Stats,
  User,
} from '../types'

export async function login(username: string, password: string): Promise<User> {
  const { data } = await http.post<User>('/auth/login', { username, password })
  return data
}

export async function logout(): Promise<void> {
  await http.post('/auth/logout')
}

export async function me(): Promise<User> {
  const { data } = await http.get<User>('/auth/me')
  return data
}

export interface ParticipantQuery {
  q?: string
  status?: string
  page?: number
  page_size?: number
}

export async function getParticipants(params: ParticipantQuery): Promise<ParticipantList> {
  const { data } = await http.get<ParticipantList>('/participants', { params })
  return data
}

export async function createParticipant(payload: {
  name: string
  email: string
  code?: string
}): Promise<Participant> {
  const { data } = await http.post<Participant>('/participants', payload)
  return data
}

export async function updateParticipant(
  id: string,
  payload: { name?: string; email?: string; code?: string },
): Promise<Participant> {
  const { data } = await http.patch<Participant>(`/participants/${id}`, payload)
  return data
}

export async function lookup(payload: {
  qr_token?: string
  code?: string
}): Promise<LookupResult> {
  const { data } = await http.post<LookupResult>('/participants/lookup', payload)
  return data
}

export async function checkIn(payload: {
  participant_id: string
  source: 'qr' | 'manual'
}): Promise<CheckInResult> {
  const { data } = await http.post<CheckInResult>('/checkins', payload)
  return data
}

export async function addToStageQueue(participantId: string): Promise<unknown> {
  const { data } = await http.post('/stage/queue', { participant_id: participantId })
  return data
}

export async function getStageQueue(): Promise<StageQueueResponse> {
  const { data } = await http.get<StageQueueResponse>('/stage/queue')
  return data
}

export async function callNext(): Promise<CallNextResult> {
  const { data } = await http.post<CallNextResult>('/stage/call-next')
  return data
}

export async function completeEntry(entryId: string): Promise<CompleteResult> {
  const { data } = await http.post<CompleteResult>(`/stage/entries/${entryId}/complete`)
  return data
}

export async function getStageState(): Promise<StageState> {
  const { data } = await http.get<StageState>('/stage/state')
  return data
}

export async function getStats(): Promise<Stats> {
  const { data } = await http.get<Stats>('/stats/dashboard')
  return data
}

export function qrUrl(participantId: string): string {
  return `/api/v1/participants/${participantId}/qr.png?ts=${Date.now()}`
}