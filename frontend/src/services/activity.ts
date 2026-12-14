import { apiRequest } from '../lib/api'

export interface ActivityItem {
  id: string
  activity_type: 'analysis' | 'cleaning' | 'report'
  dataset_name: string
  status: string
  description: string
  created_at: string
}

export interface ActivitySummary {
  analyses_completed: number
  cleaning_operations: number
  reports_generated: number
  recent_activity: ActivityItem[]
}

export function getActivity(): Promise<ActivitySummary> {
  return apiRequest<ActivitySummary>('/activity')
}
