import { useEffect, useState } from 'react'
import {
  getAuthenticatedUser,
  type AuthenticatedUser,
} from '../services/auth'

interface IdentityResult {
  userId: string
  user: AuthenticatedUser | null
  error: string | null
}

export function useBackendIdentity(userId: string | undefined) {
  const [result, setResult] = useState<IdentityResult | null>(null)

  useEffect(() => {
    if (!userId) return

    let active = true

    getAuthenticatedUser()
      .then((user) => {
        if (active) {
          setResult({ userId, user, error: null })
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setResult({
            userId,
            user: null,
            error:
              error instanceof Error
                ? error.message
                : 'Unable to verify your backend identity.',
          })
        }
      })

    return () => {
      active = false
    }
  }, [userId])

  if (!userId || result?.userId !== userId) {
    return { user: null, error: null }
  }

  return { user: result.user, error: result.error }
}
