import { apiDownload, apiRequest } from '../lib/api'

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

export interface DatasetAnalysisResponse {
  dataset_id: string
  filename: string
  overview: {
    total_rows: number
    total_columns: number
    duplicate_rows: number
    missing_values: number
    memory_usage_bytes: number
  }
  columns: {
    column_name: string
    data_type: string
    non_null_count: number
    missing_count: number
    missing_percentage: number
    unique_values: number
  }[]
  numerical_summaries: {
    column_name: string
    count: number
    mean: number | null
    median: number | null
    standard_deviation: number | null
    minimum: number | null
    maximum: number | null
    first_quartile: number | null
    third_quartile: number | null
  }[]
  categorical_summaries: {
    column_name: string
    unique_values: number
    most_frequent_value: string | null
    most_frequent_count: number
  }[]
  insights: {
    title: string
    description: string
    severity: 'info' | 'warning'
  }[]
}

export interface DatasetCleaningConfig {
  trim_whitespace: boolean
  normalize_column_names: boolean
  drop_duplicates: boolean
  fill_missing_values: Record<string, string | number>
  drop_missing_rows: string[]
  type_conversions: Record<
    string,
    'numeric' | 'datetime' | 'string' | 'float64' | 'int64' | 'category'
  >
  outlier_columns: string[]
}

export interface DatasetCleaningResponse {
  dataset_id: string
  filename: string
  original_rows: number
  cleaned_rows: number
  actions: {
    action: string
    column_name: string | null
    rows_affected: number
    details: string
  }[]
  outlier_flags: Record<string, number[]>
  preview: Record<string, unknown>[]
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

export function analyzeDataset(
  datasetId: string,
): Promise<DatasetAnalysisResponse> {
  return apiRequest<DatasetAnalysisResponse>(
    `/datasets/${encodeURIComponent(datasetId)}/analysis`,
  )
}

export function cleanDataset(
  datasetId: string,
  config: DatasetCleaningConfig,
): Promise<DatasetCleaningResponse> {
  return apiRequest<DatasetCleaningResponse>(
    `/datasets/${encodeURIComponent(datasetId)}/clean`,
    {
      method: 'POST',
      body: JSON.stringify(config),
    },
  )
}

export function downloadCleanedDataset(
  datasetId: string,
  config: DatasetCleaningConfig,
): Promise<Blob> {
  return apiDownload(
    `/datasets/${encodeURIComponent(datasetId)}/clean/export`,
    {
      method: 'POST',
      body: JSON.stringify(config),
    },
  )
}

export function downloadDatasetReport(
  datasetId: string,
  format: 'html' | 'markdown',
): Promise<Blob> {
  const query = new URLSearchParams({ format })
  return apiDownload(
    `/datasets/${encodeURIComponent(datasetId)}/report?${query}`,
  )
}
