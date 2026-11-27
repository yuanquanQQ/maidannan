import { errorMessage, toApiError } from '../api/http'

export function messageOf(error: unknown): string {
  return errorMessage(error)
}

export function codeOf(error: unknown): string {
  return toApiError(error).code
}