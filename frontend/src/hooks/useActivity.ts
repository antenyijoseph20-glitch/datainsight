import { useEffect, useState } from 'react'
import { getActivity, type ActivitySummary } from '../services/activity'

interface ActivityResult {
  userId: string
  requestKey: number
  activity: ActivitySummary
  error: string | null
}

export function useActivity(userId: string | undefined) {
  const [result, setResult] = useState<ActivityResult | null>(null)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    if (!userId) return

    let active = true

    getActivity()
      .then((activity) => {
        if (active) {
          setResult({
            userId,
            requestKey: reloadKey,
            activity,
            error: null,
          })
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setResult({
            userId,
            requestKey: reloadKey,
            activity: {
              analyses_completed: 0,
              cleaning_operations: 0,
              reports_generated: 0,
              recent_activity: [],
            },
            error:
              error instanceof Error
                ? error.message
                : 'Unable to load activity history.',
          })
        }
      })

    return () => {
      active = false
    }
  }, [userId, reloadKey])

  const currentResult =
    result && result.userId === userId && result.requestKey === reloadKey
      ? result
      : null

  return {
    activity: currentResult?.activity ?? null,
    loading: Boolean(userId) && !currentResult,
    error: currentResult?.error ?? null,
    retry: () => setReloadKey((current) => current + 1),
  }
}
