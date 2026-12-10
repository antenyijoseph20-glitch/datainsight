import { apiRequest } from '../lib/api'

export interface AuthenticatedUser {
  id: string
  email: string | null
  user_metadata: Record<string, unknown>
}

export async function getAuthenticatedUser(): Promise<AuthenticatedUser> {
  return apiRequest<AuthenticatedUser>('/auth/me')
}
