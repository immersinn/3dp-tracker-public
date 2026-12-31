import { log } from '../lib/logger'

const BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export async function request<T>(
  method: string,
  path: string,
  body?: unknown,
): Promise<T> {
  let res: Response
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : {},
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch (error) {
    log.error('[API transport]', method, path, error)
    throw error
  }
  if (!res.ok) {
    log.error('[API response]', method, path, '→', res.status)
    throw new Error(`${method} ${path} → ${res.status}`)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}
