import { supabase } from './supabase'

const configuredApiBaseUrl = import.meta.env.VITE_API_BASE_URL

if (!configuredApiBaseUrl) {
  throw new Error('Missing API configuration. Check frontend/.env.local.')
}

const API_BASE_URL = configuredApiBaseUrl.replace(/\/+$/, '')

export class ApiError extends Error {
  readonly status: number
  readonly details?: unknown

  constructor(
    message: string,
    status: number,
    details?: unknown,
  ) {
    super(message)

    this.name = 'ApiError'
    this.status = status
    this.details = details
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const {
    data: { session },
    error: sessionError,
  } = await supabase.auth.getSession()

  if (sessionError) {
    throw new ApiError(
      'Unable to retrieve your authentication session.',
      401,
      sessionError.message,
    )
  }

  if (!session?.access_token) {
    throw new ApiError('You must sign in to access this resource.', 401)
  }

  const headers = new Headers(options.headers)

  headers.set('Authorization', `Bearer ${session.access_token}`)

  if (options.body && !(options.body instanceof FormData)) {
    if (!headers.has('Content-Type')) {
      headers.set('Content-Type', 'application/json')
    }
  }

  const endpoint = path.replace(/^\/+/, '')

  const response = await fetch(`${API_BASE_URL}/${endpoint}`, {
    ...options,
    headers,
  })

  if (!response.ok) {
    const details: unknown = await response.json().catch(() => null)

    let message = `API request failed with status ${response.status}.`

    if (
      typeof details === 'object' &&
      details !== null &&
      'detail' in details
    ) {
      const detail = details.detail

      if (typeof detail === 'string') {
        message = detail
      }
    }

    throw new ApiError(message, response.status, details)
  }

  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}
