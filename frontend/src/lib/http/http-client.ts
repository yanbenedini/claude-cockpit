/**
 * HTTP Client: encapsula fetch, headers, interceptors e erros.
 * Nenhum service fala com fetch direto; nenhum componente fala com este modulo.
 */
import type { z } from 'zod'

const DEFAULT_BASE_URL = '/api'
const PROBLEM_MEDIA_TYPE = 'application/problem+json'

export interface ProblemDetails {
  type: string
  title: string
  status: number
  detail: string
  instance?: string
}

/** Erro tipado com o Problem Details (RFC 7807) devolvido pela API. */
export class HttpError extends Error {
  readonly status: number
  readonly problem: ProblemDetails | null

  constructor(message: string, status: number, problem: ProblemDetails | null) {
    super(message)
    this.name = 'HttpError'
    this.status = status
    this.problem = problem
  }
}

function resolveBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL
  return typeof configured === 'string' && configured.length > 0 ? configured : DEFAULT_BASE_URL
}

async function readProblem(response: Response): Promise<ProblemDetails | null> {
  const contentType = response.headers.get('content-type') ?? ''
  if (!contentType.includes(PROBLEM_MEDIA_TYPE) && !contentType.includes('json')) return null
  try {
    const body: unknown = await response.json()
    if (body && typeof body === 'object' && 'title' in body) return body as ProblemDetails
    return null
  } catch {
    return null
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  body?: unknown
  query?: Record<string, string | number | undefined>
  signal?: AbortSignal
}

function buildUrl(path: string, query?: RequestOptions['query']): string {
  const url = `${resolveBaseUrl()}${path}`
  if (!query) return url
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== '') params.set(key, String(value))
  }
  const suffix = params.toString()
  return suffix ? `${url}?${suffix}` : url
}

async function request(path: string, options: RequestOptions = {}): Promise<Response> {
  const { method = 'GET', body, query, signal } = options
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'

  const response = await fetch(buildUrl(path, query), {
    method,
    headers,
    signal,
    body: body === undefined ? undefined : JSON.stringify(body),
  })

  if (!response.ok) {
    const problem = await readProblem(response)
    throw new HttpError(
      problem?.detail ?? problem?.title ?? `Falha HTTP ${response.status}`,
      response.status,
      problem,
    )
  }
  return response
}

/** GET validado por schema Zod -- resposta fora do contrato virou erro aqui. */
export async function getJson<TSchema extends z.ZodType>(
  path: string,
  schema: TSchema,
  options: Omit<RequestOptions, 'method' | 'body'> = {},
): Promise<z.infer<TSchema>> {
  const response = await request(path, { ...options, method: 'GET' })
  const payload: unknown = await response.json()
  return schema.parse(payload) as z.infer<TSchema>
}

/** POST/PATCH/DELETE que devolvem corpo JSON validado. */
export async function sendJson<TSchema extends z.ZodType>(
  path: string,
  schema: TSchema,
  options: RequestOptions & { method: 'POST' | 'PATCH' | 'DELETE' },
): Promise<z.infer<TSchema>> {
  const response = await request(path, options)
  const payload: unknown = await response.json()
  return schema.parse(payload) as z.infer<TSchema>
}

export async function remove(path: string): Promise<void> {
  await request(path, { method: 'DELETE' })
}
