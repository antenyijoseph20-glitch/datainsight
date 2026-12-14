import { useMemo, useRef, useState } from 'react'
import CleaningPanel from './CleaningPanel'
import { downloadBlob } from './lib/download'
import {
  analyzeDataset,
  downloadDatasetReport,
  inspectDataset,
  uploadDataset,
  type Dataset,
  type DatasetAnalysisResponse,
  type DatasetInspection,
} from './services/datasets'

interface Props {
  datasets: Dataset[]
  loading: boolean
  error: string | null
  onRetry: () => void
  uploadOpen: boolean
  onUploadOpen: () => void
  onUploadClose: () => void
  onUploaded: () => void
  onActivity: () => void
}

const MAX_FILE_SIZE = 50 * 1024 * 1024

function formatBytes(bytes: number) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function formatDate(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Date unavailable'

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

export default function DatasetsPage({
  datasets,
  loading,
  error,
  onRetry,
  uploadOpen,
  onUploadOpen,
  onUploadClose,
  onUploaded,
  onActivity,
}: Props) {
  const fileInput = useRef<HTMLInputElement>(null)

  const [search, setSearch] = useState('')
  const [formatFilter, setFormatFilter] = useState('all')
  const [file, setFile] = useState<File | null>(null)
  const [inspection, setInspection] = useState<DatasetInspection | null>(null)
  const [inspecting, setInspecting] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [analysisDatasetId, setAnalysisDatasetId] = useState<string | null>(
    null,
  )
  const [analysis, setAnalysis] = useState<DatasetAnalysisResponse | null>(
    null,
  )
  const [analysisLoading, setAnalysisLoading] = useState(false)
  const [analysisError, setAnalysisError] = useState<string | null>(null)
  const [cleaningDataset, setCleaningDataset] = useState<Dataset | null>(null)
  const [reportLoadingId, setReportLoadingId] = useState<string | null>(null)
  const [reportError, setReportError] = useState<string | null>(null)

  const filteredDatasets = useMemo(() => {
    const term = search.trim().toLowerCase()

    return datasets.filter((dataset) => {
      const matchesSearch =
        !term ||
        dataset.filename.toLowerCase().includes(term) ||
        dataset.name.toLowerCase().includes(term)

      const matchesFormat =
        formatFilter === 'all' ||
        dataset.file_format.toLowerCase() === formatFilter

      return matchesSearch && matchesFormat
    })
  }, [datasets, search, formatFilter])

  const totalSize = datasets.reduce(
    (total, dataset) => total + dataset.file_size_bytes,
    0,
  )

  function clearSelection() {
    setFile(null)
    setInspection(null)
    setUploadError(null)

    if (fileInput.current) fileInput.current.value = ''
  }

  function closeUpload() {
    clearSelection()
    onUploadClose()
  }

  async function handleFileSelection(selectedFile?: File) {
    if (!selectedFile) return

    clearSelection()
    setSuccess(null)
    setFile(selectedFile)

    const extension = selectedFile.name.split('.').pop()?.toLowerCase()

    if (extension !== 'csv' && extension !== 'xlsx') {
      setUploadError('Choose a CSV or XLSX file.')
      return
    }

    if (selectedFile.size > MAX_FILE_SIZE) {
      setUploadError('This file exceeds the 50 MB upload limit.')
      return
    }

    if (selectedFile.size === 0) {
      setUploadError('The selected file is empty.')
      return
    }

    setInspecting(true)

    try {
      const result = await inspectDataset(selectedFile)
      setInspection(result)
    } catch (err) {
      setUploadError(
        err instanceof Error ? err.message : 'Unable to inspect this file.',
      )
    } finally {
      setInspecting(false)
    }
  }

  async function handleUpload() {
    if (!file || !inspection?.validation.is_valid || uploading) return

    setUploading(true)
    setUploadError(null)

    try {
      const result = await uploadDataset(file)
      setSuccess(`${result.filename} was uploaded successfully.`)
      clearSelection()
      onUploadClose()
      onUploaded()
    } catch (err) {
      setUploadError(
        err instanceof Error ? err.message : 'Unable to upload this dataset.',
      )
    } finally {
      setUploading(false)
    }
  }

  async function handleAnalyze(dataset: Dataset) {
    setCleaningDataset(null)
    setAnalysisDatasetId(dataset.id)
    setAnalysis(null)
    setAnalysisError(null)
    setAnalysisLoading(true)

    try {
      setAnalysis(await analyzeDataset(dataset.id))
      onActivity()
    } catch (err) {
      setAnalysisError(
        err instanceof Error ? err.message : 'Unable to analyze this dataset.',
      )
    } finally {
      setAnalysisLoading(false)
    }
  }

  function closeAnalysis() {
    setAnalysisDatasetId(null)
    setAnalysis(null)
    setAnalysisError(null)
  }

  function openCleaning(dataset: Dataset) {
    setAnalysisDatasetId(null)
    setAnalysis(null)
    setAnalysisError(null)
    setCleaningDataset(dataset)
  }

  async function handleReport(
    dataset: Dataset,
    format: 'html' | 'markdown',
  ) {
    setReportLoadingId(dataset.id)
    setReportError(null)

    try {
      const report = await downloadDatasetReport(dataset.id, format)
      const stem = dataset.filename
        .replace(/\.[^.]+$/, '')
        .replace(/[^A-Za-z0-9._-]+/g, '_')
      downloadBlob(
        report,
        `${stem || 'dataset'}-report.${format === 'html' ? 'html' : 'md'}`,
      )
      onActivity()
      setSuccess(
        `${dataset.filename} report downloaded as ${format.toUpperCase()}.`,
      )
    } catch (err) {
      setReportError(
        err instanceof Error
          ? err.message
          : 'Unable to generate this report.',
      )
    } finally {
      setReportLoadingId(null)
    }
  }

  const validCount = datasets.filter(
    (dataset) => dataset.status.toLowerCase() === 'uploaded',
  ).length

  return (
    <div className="mx-auto max-w-7xl space-y-7 px-5 py-8 sm:px-8">
      <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <p className="text-sm font-medium text-brand-600">DATA MANAGEMENT</p>
          <h1 className="mt-2 text-2xl font-bold tracking-tight text-ink-950 sm:text-3xl">
            Datasets
          </h1>
          <p className="mt-2 text-sm leading-6 text-ink-500">
            Upload, inspect and manage datasets in your private workspace.
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            setSuccess(null)
            onUploadOpen()
          }}
          className="self-start rounded-lg bg-brand-600 px-5 py-3 text-sm font-semibold text-white hover:bg-brand-700"
        >
          + Upload dataset
        </button>
      </section>

      {success && (
        <p
          role="status"
          className="rounded-lg bg-emerald-50 px-4 py-3 text-sm text-emerald-800"
        >
          {success}
        </p>
      )}

      <section
        className="grid gap-4 sm:grid-cols-3"
        aria-label="Dataset statistics"
      >
        {[
          ['Total datasets', loading ? '…' : datasets.length.toLocaleString()],
          ['Successfully uploaded', loading ? '…' : validCount.toLocaleString()],
          ['Total storage used', loading ? '…' : formatBytes(totalSize)],
        ].map(([label, value]) => (
          <article
            key={label}
            className="rounded-xl border border-line bg-white p-5 shadow-sm"
          >
            <p className="text-sm text-ink-500">{label}</p>
            <p className="mt-4 text-2xl font-bold text-ink-950">{value}</p>
          </article>
        ))}
      </section>

      {uploadOpen && (
        <section className="rounded-xl border border-line bg-white p-5 shadow-sm sm:p-6">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="font-semibold text-ink-950">Upload a dataset</h2>
              <p className="mt-1 text-sm text-ink-500">
                Choose a CSV or XLSX file up to 50 MB. It will be inspected
                before saving.
              </p>
            </div>
            <button
              type="button"
              onClick={closeUpload}
              disabled={inspecting || uploading}
              className="rounded-lg border border-line px-3 py-2 text-sm disabled:cursor-not-allowed disabled:opacity-50"
            >
              Close
            </button>
          </div>

          <div className="mt-5 rounded-xl border-2 border-dashed border-slate-200 bg-slate-50 p-6 text-center">
            <input
              ref={fileInput}
              type="file"
              accept=".csv,.xlsx"
              disabled={inspecting || uploading}
              className="sr-only"
              aria-label="Choose a CSV or XLSX dataset"
              onChange={(event) =>
                void handleFileSelection(event.target.files?.[0])
              }
            />

            <p className="text-lg text-brand-600" aria-hidden="true">
              ⇧
            </p>
            <p className="mt-2 text-sm font-semibold text-ink-700">
              Select a dataset from your device
            </p>
            <p className="mt-1 text-xs text-ink-500">
              CSV or XLSX · Maximum 50 MB
            </p>

            <button
              type="button"
              onClick={() => fileInput.current?.click()}
              disabled={inspecting || uploading}
              className="mt-4 rounded-lg border border-line bg-white px-4 py-2 text-sm font-semibold disabled:opacity-50"
            >
              Browse files
            </button>

            {file && (
              <p className="mt-3 break-all text-xs text-ink-500">
                {file.name} · {formatBytes(file.size)}
              </p>
            )}
          </div>

          {inspecting && (
            <p role="status" className="mt-4 text-sm text-ink-500">
              Inspecting your dataset…
            </p>
          )}

          {inspection && (
            <div className="mt-5 rounded-lg border border-line p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-semibold text-ink-800">
                  Inspection results
                </h3>
                <span
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${
                    inspection.validation.is_valid
                      ? 'bg-emerald-50 text-emerald-700'
                      : 'bg-red-50 text-red-700'
                  }`}
                >
                  {inspection.validation.is_valid
                    ? 'Ready to upload'
                    : 'Needs attention'}
                </span>
              </div>

              <div className="mt-4 grid gap-3 sm:grid-cols-4">
                {[
                  ['Format', inspection.file_format.toUpperCase()],
                  ['File size', formatBytes(inspection.file_size_bytes)],
                  ['Rows', inspection.row_count.toLocaleString()],
                  ['Columns', inspection.column_count.toLocaleString()],
                ].map(([label, value]) => (
                  <div key={label} className="rounded-lg bg-slate-50 p-3">
                    <p className="text-xs text-ink-500">{label}</p>
                    <p className="mt-1 text-sm font-semibold text-ink-800">
                      {value}
                    </p>
                  </div>
                ))}
              </div>

              {inspection.validation.errors.length > 0 && (
                <div className="mt-4 rounded-lg bg-red-50 p-3">
                  <p className="text-sm font-semibold text-red-800">
                    Validation errors
                  </p>
                  <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-red-700">
                    {inspection.validation.errors.map((message, index) => (
                      <li key={`${index}-${message}`}>{message}</li>
                    ))}
                  </ul>
                </div>
              )}

              {inspection.validation.warnings.length > 0 && (
                <div className="mt-4 rounded-lg bg-amber-50 p-3">
                  <p className="text-sm font-semibold text-amber-800">
                    Warnings
                  </p>
                  <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-amber-700">
                    {inspection.validation.warnings.map((message, index) => (
                      <li key={`${index}-${message}`}>{message}</li>
                    ))}
                  </ul>
                </div>
              )}

              {inspection.validation.is_valid && (
                <p className="mt-4 text-sm text-ink-600">
                  The file passed inspection. Confirm below to save it to your
                  workspace.
                </p>
              )}
            </div>
          )}

          {uploadError && (
            <p
              role="alert"
              className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700"
            >
              {uploadError}
            </p>
          )}

          <div className="mt-5 flex flex-wrap justify-end gap-3">
            <button
              type="button"
              onClick={clearSelection}
              disabled={uploading || inspecting}
              className="rounded-lg border border-line px-4 py-2.5 text-sm font-semibold disabled:opacity-50"
            >
              Clear selection
            </button>
            <button
              type="button"
              onClick={() => void handleUpload()}
              disabled={
                !inspection?.validation.is_valid ||
                !file ||
                uploading ||
                inspecting
              }
              className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {uploading ? 'Uploading…' : 'Confirm and upload'}
            </button>
          </div>
        </section>
      )}

      {analysisDatasetId && (
        <section
          className="space-y-5 rounded-xl border border-line bg-white p-5 shadow-sm sm:p-6"
          aria-label="Dataset analysis"
        >
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-sm font-medium text-brand-600">
                DATA ANALYSIS
              </p>
              <h2 className="mt-1 text-xl font-bold text-ink-950">
                {analysis?.filename ??
                  datasets.find(
                    (dataset) => dataset.id === analysisDatasetId,
                  )?.filename ??
                  'Dataset analysis'}
              </h2>
              <p className="mt-1 text-sm text-ink-500">
                Dataset profile, descriptive statistics and data-quality
                observations.
              </p>
            </div>
            <button
              type="button"
              onClick={closeAnalysis}
              disabled={analysisLoading}
              className="rounded-lg border border-line px-3 py-2 text-sm disabled:opacity-50"
            >
              Close analysis
            </button>
          </div>

          {analysisLoading && (
            <p role="status" className="py-8 text-center text-sm text-ink-500">
              Analyzing your dataset…
            </p>
          )}

          {analysisError && (
            <div className="rounded-lg bg-red-50 px-4 py-3">
              <p role="alert" className="text-sm text-red-700">
                {analysisError}
              </p>
              <button
                type="button"
                onClick={() => {
                  const dataset = datasets.find(
                    (item) => item.id === analysisDatasetId,
                  )
                  if (dataset) void handleAnalyze(dataset)
                }}
                disabled={analysisLoading}
                className="mt-2 text-sm font-semibold text-red-800 disabled:opacity-50"
              >
                Try again
              </button>
            </div>
          )}

          {analysis && (
            <>
              <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
                {[
                  ['Rows', analysis.overview.total_rows],
                  ['Columns', analysis.overview.total_columns],
                  ['Missing values', analysis.overview.missing_values],
                  ['Duplicate rows', analysis.overview.duplicate_rows],
                  [
                    'Memory usage',
                    formatBytes(analysis.overview.memory_usage_bytes),
                  ],
                ].map(([label, value]) => (
                  <article
                    key={label}
                    className="rounded-lg bg-slate-50 p-4"
                  >
                    <p className="text-xs text-ink-500">{label}</p>
                    <p className="mt-2 text-xl font-bold text-ink-950">
                      {value.toLocaleString()}
                    </p>
                  </article>
                ))}
              </div>

              <div>
                <h3 className="font-semibold text-ink-950">Data quality</h3>
                <ul className="mt-3 space-y-2">
                  {analysis.insights.map((insight) => (
                    <li
                      key={insight.title}
                      className={`rounded-lg px-4 py-3 text-sm ${
                        insight.severity === 'warning'
                          ? 'bg-amber-50 text-amber-900'
                          : 'bg-emerald-50 text-emerald-900'
                      }`}
                    >
                      <p className="font-semibold">{insight.title}</p>
                      <p className="mt-1">{insight.description}</p>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="overflow-x-auto">
                <h3 className="mb-3 font-semibold text-ink-950">
                  Column profile
                </h3>
                <table className="w-full min-w-[640px] text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-ink-500">
                    <tr>
                      <th className="px-3 py-2 font-semibold">Column</th>
                      <th className="px-3 py-2 font-semibold">Type</th>
                      <th className="px-3 py-2 font-semibold">Non-empty</th>
                      <th className="px-3 py-2 font-semibold">Missing</th>
                      <th className="px-3 py-2 font-semibold">Unique</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {analysis.columns.map((column) => (
                      <tr key={column.column_name}>
                        <td className="px-3 py-3 font-medium text-ink-800">
                          {column.column_name}
                        </td>
                        <td className="px-3 py-3 text-ink-600">
                          {column.data_type}
                        </td>
                        <td className="px-3 py-3 text-ink-600">
                          {column.non_null_count.toLocaleString()}
                        </td>
                        <td className="px-3 py-3 text-ink-600">
                          {column.missing_count.toLocaleString()} (
                          {column.missing_percentage}%)
                        </td>
                        <td className="px-3 py-3 text-ink-600">
                          {column.unique_values.toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {analysis.numerical_summaries.length > 0 && (
                <div className="overflow-x-auto">
                  <h3 className="mb-3 font-semibold text-ink-950">
                    Numerical summaries
                  </h3>
                  <table className="w-full min-w-[960px] text-left text-sm">
                    <thead className="bg-slate-50 text-xs uppercase text-ink-500">
                      <tr>
                        <th className="px-3 py-2 font-semibold">Column</th>
                        <th className="px-3 py-2 font-semibold">Count</th>
                        <th className="px-3 py-2 font-semibold">Mean</th>
                        <th className="px-3 py-2 font-semibold">Median</th>
                        <th className="px-3 py-2 font-semibold">Std. dev.</th>
                        <th className="px-3 py-2 font-semibold">Q1</th>
                        <th className="px-3 py-2 font-semibold">Q3</th>
                        <th className="px-3 py-2 font-semibold">Min</th>
                        <th className="px-3 py-2 font-semibold">Max</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-line">
                      {analysis.numerical_summaries.map((summary) => (
                        <tr key={summary.column_name}>
                          <td className="px-3 py-3 font-medium text-ink-800">
                            {summary.column_name}
                          </td>
                          <td className="px-3 py-3 text-ink-600">
                            {summary.count.toLocaleString()}
                          </td>
                          {[
                            summary.mean,
                            summary.median,
                            summary.standard_deviation,
                            summary.first_quartile,
                            summary.third_quartile,
                            summary.minimum,
                            summary.maximum,
                          ].map((value, index) => (
                            <td
                              key={`${summary.column_name}-${index}`}
                              className="px-3 py-3 text-ink-600"
                            >
                              {value === null
                                ? '—'
                                : value.toLocaleString(undefined, {
                                    maximumFractionDigits: 2,
                                  })}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {analysis.categorical_summaries.length > 0 && (
                <div className="overflow-x-auto">
                  <h3 className="mb-3 font-semibold text-ink-950">
                    Categorical summaries
                  </h3>
                  <table className="w-full min-w-[560px] text-left text-sm">
                    <thead className="bg-slate-50 text-xs uppercase text-ink-500">
                      <tr>
                        <th className="px-3 py-2 font-semibold">Column</th>
                        <th className="px-3 py-2 font-semibold">Unique</th>
                        <th className="px-3 py-2 font-semibold">
                          Most frequent
                        </th>
                        <th className="px-3 py-2 font-semibold">Count</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-line">
                      {analysis.categorical_summaries.map((summary) => (
                        <tr key={summary.column_name}>
                          <td className="px-3 py-3 font-medium text-ink-800">
                            {summary.column_name}
                          </td>
                          <td className="px-3 py-3 text-ink-600">
                            {summary.unique_values.toLocaleString()}
                          </td>
                          <td className="px-3 py-3 text-ink-600">
                            {summary.most_frequent_value ?? '—'}
                          </td>
                          <td className="px-3 py-3 text-ink-600">
                            {summary.most_frequent_count.toLocaleString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </section>
      )}

      {cleaningDataset && (
        <CleaningPanel
          key={cleaningDataset.id}
          dataset={cleaningDataset}
          onClose={() => setCleaningDataset(null)}
          onActivity={onActivity}
        />
      )}

      {reportError && (
        <p role="alert" className="rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">
          {reportError}
        </p>
      )}

      <section className="overflow-hidden rounded-xl border border-line bg-white shadow-sm">
        <div className="border-b border-line px-5 py-5 sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-semibold text-ink-950">Your datasets</h2>
              <p className="mt-1 text-sm text-ink-500">
                Search and filter files saved in your workspace.
              </p>
            </div>
            <span className="text-xs text-ink-400">
              {filteredDatasets.length} of {datasets.length} files
            </span>
          </div>

          <div className="mt-4 flex flex-col gap-3 sm:flex-row">
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search by filename…"
              aria-label="Search datasets"
              className="min-w-0 flex-1 rounded-lg border border-line px-3 py-2.5 text-sm outline-none focus:border-brand-500"
            />
            <select
              value={formatFilter}
              onChange={(event) => setFormatFilter(event.target.value)}
              aria-label="Filter by file format"
              className="rounded-lg border border-line bg-white px-3 py-2.5 text-sm sm:w-40"
            >
              <option value="all">All formats</option>
              <option value="csv">CSV</option>
              <option value="xlsx">XLSX</option>
            </select>
          </div>
        </div>

        {loading ? (
          <p className="px-6 py-12 text-center text-sm text-ink-500">
            Loading your datasets…
          </p>
        ) : error ? (
          <div className="px-6 py-10 text-center">
            <p role="alert" className="text-sm text-red-600">
              {error}
            </p>
            <button
              type="button"
              onClick={onRetry}
              className="mt-3 text-sm font-semibold text-brand-600"
            >
              Try again
            </button>
          </div>
        ) : datasets.length === 0 ? (
          <div className="px-6 py-12 text-center">
            <p className="text-sm font-semibold text-ink-700">
              No datasets yet
            </p>
            <p className="mt-2 text-sm text-ink-500">
              Upload your first CSV or XLSX file to get started.
            </p>
          </div>
        ) : filteredDatasets.length === 0 ? (
          <div className="px-6 py-12 text-center">
            <p className="text-sm font-semibold text-ink-700">
              No matching datasets
            </p>
            <p className="mt-2 text-sm text-ink-500">
              Try another search term or file format.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[1220px] text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-ink-500">
                <tr>
                  <th className="px-6 py-3 font-semibold">Dataset</th>
                  <th className="px-4 py-3 font-semibold">Rows / columns</th>
                  <th className="px-4 py-3 font-semibold">File size</th>
                  <th className="px-4 py-3 font-semibold">Date added</th>
                  <th className="px-6 py-3 font-semibold">Status</th>
                  <th className="px-6 py-3 font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {filteredDatasets.map((dataset) => (
                  <tr key={dataset.id} className="hover:bg-slate-50/70">
                    <td className="px-6 py-4">
                      <p className="font-semibold text-ink-800">
                        {dataset.filename}
                      </p>
                      <p className="mt-1 text-xs text-ink-400">
                        {dataset.file_format.toUpperCase()}
                      </p>
                    </td>
                    <td className="px-4 py-4 text-ink-600">
                      {dataset.row_count?.toLocaleString() ?? '—'} /{' '}
                      {dataset.column_count?.toLocaleString() ?? '—'}
                    </td>
                    <td className="px-4 py-4 text-ink-600">
                      {formatBytes(dataset.file_size_bytes)}
                    </td>
                    <td className="px-4 py-4 text-ink-600">
                      {formatDate(dataset.created_at)}
                    </td>
                    <td className="px-6 py-4">
                      <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium capitalize text-emerald-700">
                        {dataset.status}
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex flex-wrap gap-2">
                        <button
                          type="button"
                          onClick={() => void handleAnalyze(dataset)}
                          disabled={analysisLoading || reportLoadingId !== null}
                          aria-label={`Analyze ${dataset.filename}`}
                          className="rounded-lg border border-line px-3 py-2 text-xs font-semibold text-brand-700 hover:bg-brand-50 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          {analysisLoading &&
                          analysisDatasetId === dataset.id
                            ? 'Analyzing…'
                            : 'Analyze'}
                        </button>
                        <button
                          type="button"
                          onClick={() => openCleaning(dataset)}
                          disabled={analysisLoading || reportLoadingId !== null}
                          aria-label={`Clean ${dataset.filename}`}
                          className="rounded-lg border border-line px-3 py-2 text-xs font-semibold text-ink-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          Clean
                        </button>
                        <button
                          type="button"
                          onClick={() => void handleReport(dataset, 'html')}
                          disabled={reportLoadingId !== null}
                          aria-label={`Download HTML report for ${dataset.filename}`}
                          className="rounded-lg border border-line px-3 py-2 text-xs font-semibold text-ink-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          {reportLoadingId === dataset.id
                            ? 'Preparing…'
                            : 'HTML report'}
                        </button>
                        <button
                          type="button"
                          onClick={() => void handleReport(dataset, 'markdown')}
                          disabled={reportLoadingId !== null}
                          aria-label={`Download Markdown report for ${dataset.filename}`}
                          className="rounded-lg border border-line px-3 py-2 text-xs font-semibold text-ink-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          Markdown
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="border-t border-line px-6 py-4">
          <p className="text-xs text-ink-400">
            Cleaning previews and reports are generated from your dataset.
            Downloaded cleaned copies never overwrite the original.
          </p>
        </div>
      </section>
    </div>
  )
}
