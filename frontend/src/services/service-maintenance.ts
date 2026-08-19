/** Services de manutencao: exclusao de sessao/task e lixeira. */
import { getJson, sendJson } from '../lib/http/http-client'
import {
  deleteOutcomeSchema,
  purgeSchema,
  trashedItemSchema,
  trashSchema,
  type DeleteOutcome,
  type Trash,
  type TrashedItem,
} from '../types/api'

export function deleteSession(input: {
  accountId: string
  sessionId: string
  hard?: boolean
}): Promise<DeleteOutcome> {
  return sendJson(
    `/v1/accounts/${input.accountId}/sessions/${input.sessionId}`,
    deleteOutcomeSchema,
    { method: 'DELETE', query: { hard: input.hard ? 'true' : undefined } },
  )
}

export function deleteTask(input: {
  accountId: string
  sessionId: string
  taskIndex: number
}): Promise<DeleteOutcome> {
  return sendJson(
    `/v1/accounts/${input.accountId}/sessions/${input.sessionId}/tasks/${input.taskIndex}`,
    deleteOutcomeSchema,
    { method: 'DELETE' },
  )
}

export function fetchTrash(signal?: AbortSignal): Promise<Trash> {
  return getJson('/v1/trash', trashSchema, { signal })
}

export function restoreTrashItem(trashId: string): Promise<TrashedItem> {
  return sendJson(`/v1/trash/${trashId}/restore`, trashedItemSchema, { method: 'POST' })
}

export function purgeTrashItem(trashId: string): Promise<{ bytes_freed: number }> {
  return sendJson(`/v1/trash/${trashId}`, purgeSchema, { method: 'DELETE' })
}

export function purgeTrash(): Promise<{ bytes_freed: number }> {
  return sendJson('/v1/trash', purgeSchema, { method: 'DELETE' })
}
