import { apiRequest } from '../lib/api'

export interface DatasetValidation {
  is_valid: boolean
  errors: string[]
  warnings: string[]
}

export interface Dataset {
  id: string
  name: string
  filename: string
  file_format: string
  file_size_bytes: number
  row_count: number | null
  column_count: number | null
  status: string
  created_at: string
}

export interface DatasetInspection {
  filename: string
  file_format: string
  file_size_bytes: number
  row_count: number
  column_count: number
  validation: DatasetValidation
}

export interface DatasetUploadResult {
  id: string
  name: string
  filename: string
  file_format: string
  file_size_bytes: number
  row_count: number
  column_count: number
  status: string
  validation: DatasetValidation
}

function createDatasetFormData(file: File): FormData {
  const formData = new FormData()
  formData.append('file', file)
  return formData
}

export function listDatasets(): Promise<Dataset[]> {
  return apiRequest<Dataset[]>('/datasets')
}

export function inspectDataset(
  file: File,
): Promise<DatasetInspection> {
  return apiRequest<DatasetInspection>('/datasets/inspect', {
    method: 'POST',
    body: createDatasetFormData(file),
  })
}

export function uploadDataset(
  file: File,
): Promise<DatasetUploadResult> {
  return apiRequest<DatasetUploadResult>('/datasets/upload', {
    method: 'POST',
    body: createDatasetFormData(file),
  })
}
