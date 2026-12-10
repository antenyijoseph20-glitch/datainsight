import { useEffect, useState } from 'react'
import {
  listDatasets,
  type Dataset,
} from '../services/datasets'

interface DatasetResult {
  userId: string
  requestKey: number
  datasets: Dataset[]
  error: string | null
}

export function useDatasets(userId: string | undefined) {
  const [result, setResult] = useState<DatasetResult | null>(null)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    if (!userId) return

    let active = true

    listDatasets()
      .then((datasets) => {
        if (active) {
          setResult({
            userId,
            requestKey: reloadKey,
            datasets,
            error: null,
          })
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setResult({
            userId,
            requestKey: reloadKey,
            datasets: [],
            error: error instanceof Error
              ? error.message
              : 'Unable to load your datasets.',
          })
        }
      })

    return () => {
      active = false
    }
  }, [userId, reloadKey])

  const isCurrentUserResult = result?.userId === userId
  const isCurrentRequestResult =
    isCurrentUserResult && result?.requestKey === reloadKey

  return {
    datasets:
      isCurrentUserResult && result
        ? result.datasets
        : [],
    loading: Boolean(userId) && !isCurrentRequestResult,
    error:
      isCurrentRequestResult && result
        ? result.error
        : null,
    retry: () => setReloadKey((current) => current + 1),
  }
}
