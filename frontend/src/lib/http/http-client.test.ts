import { afterEach, describe, expect, it, vi } from 'vitest'
import { z } from 'zod'

import { getJson, HttpError, remove, sendJson } from './http-client'

const schema = z.object({ id: z.string(), value: z.number() })

function mockFetch(response: Response) {
  const spy = vi.fn().mockResolvedValue(response)
  vi.stubGlobal('fetch', spy)
  return spy
}

function jsonResponse(body: unknown, init: ResponseInit = {}): Response {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { 'content-type': 'application/json' },
    ...init,
  })
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('getJson', () => {
  it('valida a resposta contra o schema', async () => {
    mockFetch(jsonResponse({ id: 'a', value: 1 }))
    await expect(getJson('/v1/thing', schema)).resolves.toEqual({ id: 'a', value: 1 })
  })

  it('rejeita resposta fora do contrato', async () => {
    mockFetch(jsonResponse({ id: 'a', value: 'nao-numero' }))
    await expect(getJson('/v1/thing', schema)).rejects.toThrow()
  })

  it('monta querystring ignorando valores vazios', async () => {
    const spy = mockFetch(jsonResponse({ id: 'a', value: 1 }))
    await getJson('/v1/thing', schema, { query: { search: 'x', project: undefined, limit: 10 } })
    const url = String(spy.mock.calls[0]?.[0])
    expect(url).toContain('search=x')
    expect(url).toContain('limit=10')
    expect(url).not.toContain('project')
  })

  it('usa o prefixo /api por padrao', async () => {
    const spy = mockFetch(jsonResponse({ id: 'a', value: 1 }))
    await getJson('/v1/thing', schema)
    expect(String(spy.mock.calls[0]?.[0])).toBe('/api/v1/thing')
  })
})

describe('tratamento de erro', () => {
  it('converte Problem Details em HttpError', async () => {
    mockFetch(
      new Response(
        JSON.stringify({
          type: 'https://claude-cockpit/errors/account-not-found',
          title: 'Account not found',
          status: 404,
          detail: 'No account registered with id "x"',
        }),
        { status: 404, headers: { 'content-type': 'application/problem+json' } },
      ),
    )

    await expect(getJson('/v1/thing', schema)).rejects.toMatchObject({
      name: 'HttpError',
      status: 404,
      message: 'No account registered with id "x"',
    })
  })

  it('usa mensagem generica quando o corpo nao e Problem Details', async () => {
    mockFetch(new Response('boom', { status: 500 }))
    try {
      await getJson('/v1/thing', schema)
      expect.unreachable('deveria ter lancado')
    } catch (error) {
      expect(error).toBeInstanceOf(HttpError)
      expect((error as HttpError).message).toBe('Falha HTTP 500')
      expect((error as HttpError).problem).toBeNull()
    }
  })
})

describe('sendJson e remove', () => {
  it('envia corpo JSON com content-type', async () => {
    const spy = mockFetch(jsonResponse({ id: 'a', value: 1 }))
    await sendJson('/v1/thing', schema, { method: 'POST', body: { name: 'x' } })
    const init = spy.mock.calls[0]?.[1] as RequestInit
    expect(init.method).toBe('POST')
    expect(init.body).toBe('{"name":"x"}')
    expect((init.headers as Record<string, string>)['Content-Type']).toBe('application/json')
  })

  it('remove nao espera corpo de resposta', async () => {
    const spy = mockFetch(new Response(null, { status: 204 }))
    await expect(remove('/v1/thing/1')).resolves.toBeUndefined()
    expect((spy.mock.calls[0]?.[1] as RequestInit).method).toBe('DELETE')
  })
})
