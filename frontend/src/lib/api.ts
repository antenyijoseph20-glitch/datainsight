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

async function getAccessToken(): Promise<string> {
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

  return session.access_token
}

async function createApiError(response: Response): Promise<ApiError> {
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

  return new ApiError(message, response.status, details)
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const accessToken = await getAccessToken()

  const headers = new Headers(options.headers)

  headers.set('Authorization', `Bearer ${accessToken}`)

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
    throw await createApiError(response)
  }

  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}

export async function apiDownload(
  path: string,
  options: RequestInit = {},
): Promise<Blob> {
  const accessToken = await getAccessToken()
  const headers = new Headers(options.headers)
  headers.set('Authorization', `Bearer ${accessToken}`)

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
    throw await createApiError(response)
  }

  return response.blob()
}
