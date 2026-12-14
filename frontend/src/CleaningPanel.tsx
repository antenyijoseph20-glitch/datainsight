import { useEffect, useState } from 'react'
import { downloadBlob } from './lib/download'
import {
  analyzeDataset,
  cleanDataset,
  downloadCleanedDataset,
  type Dataset,
  type DatasetAnalysisResponse,
  type DatasetCleaningConfig,
  type DatasetCleaningResponse,
} from './services/datasets'

interface Props {
  dataset: Dataset
  onClose: () => void
  onActivity: () => void
}

const TYPE_CONVERSIONS = [
  ['numeric', 'Numeric'],
  ['datetime', 'Date and time'],
  ['string', 'Text'],
  ['float64', 'Decimal number'],
  ['int64', 'Whole number'],
  ['category', 'Category'],
] as const

function isNumericColumn(dataType: string) {
  return /(int|float|double|decimal|number)/i.test(dataType)
}

function toggleColumn(
  columns: string[],
  setColumns: (columns: string[]) => void,
  column: string,
  checked: boolean,
) {
  setColumns(
    checked
      ? [...columns, column]
      : columns.filter((current) => current !== column),
  )
}

function safeFileStem(filename: string) {
  return (
    filename
      .replace(/\.[^.]+$/, '')
      .replace(/[^A-Za-z0-9._-]+/g, '_')
      .replace(/^[._]+|[._]+$/g, '') || 'dataset'
  )
}

export default function CleaningPanel({
  dataset,
  onClose,
  onActivity,
}: Props) {
  const [profile, setProfile] = useState<DatasetAnalysisResponse | null>(null)
  const [profileLoading, setProfileLoading] = useState(true)
  const [running, setRunning] = useState(false)
  const [exporting, setExporting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [trimWhitespace, setTrimWhitespace] = useState(false)
  const [normalizeColumnNames, setNormalizeColumnNames] = useState(false)
  const [dropDuplicates, setDropDuplicates] = useState(false)
  const [fillValues, setFillValues] = useState<Record<string, string>>({})
  const [dropMissingRows, setDropMissingRows] = useState<string[]>([])
  const [typeConversions, setTypeConversions] = useState<
    DatasetCleaningConfig['type_conversions']
  >({})
  const [outlierColumns, setOutlierColumns] = useState<string[]>([])
  const [result, setResult] = useState<DatasetCleaningResponse | null>(null)
  const [submittedConfig, setSubmittedConfig] =
    useState<DatasetCleaningConfig | null>(null)

  useEffect(() => {
    let active = true

    analyzeDataset(dataset.id)
      .then((analysis) => {
        if (active) setProfile(analysis)
      })
      .catch((err: unknown) => {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load dataset columns.',
          )
        }
      })
      .finally(() => {
        if (active) setProfileLoading(false)
      })

    return () => {
      active = false
    }
  }, [dataset.id])

  const numericColumns =
    profile?.columns.filter((column) => isNumericColumn(column.data_type)) ?? []
  const missingColumns =
    profile?.columns.filter((column) => column.missing_count > 0) ?? []

  function buildConfig(): DatasetCleaningConfig | null {
    if (!profile) return null

    const fillMissingValues: DatasetCleaningConfig['fill_missing_values'] = {}

    for (const [column, rawValue] of Object.entries(fillValues)) {
      if (!rawValue.trim()) continue

      const profileColumn = profile.columns.find(
        (item) => item.column_name === column,
      )

      if (profileColumn && isNumericColumn(profileColumn.data_type)) {
        const numericValue = Number(rawValue)
        if (!Number.isFinite(numericValue)) {
          setError(`Enter a valid number to fill '${column}'.`)
          return null
        }
        fillMissingValues[column] = numericValue
      } else {
        fillMissingValues[column] = rawValue
      }
    }

    return {
      trim_whitespace: trimWhitespace,
      normalize_column_names: normalizeColumnNames,
      drop_duplicates: dropDuplicates,
      fill_missing_values: fillMissingValues,
      drop_missing_rows: dropMissingRows,
      type_conversions: typeConversions,
      outlier_columns: outlierColumns,
    }
  }

  async function handlePreview() {
    if (profileLoading || running || !profile) return

    const config = buildConfig()
    if (!config) return

    const hasOperation =
      config.trim_whitespace ||
      config.normalize_column_names ||
      config.drop_duplicates ||
      Object.keys(config.fill_missing_values).length > 0 ||
      config.drop_missing_rows.length > 0 ||
      Object.keys(config.type_conversions).length > 0 ||
      config.outlier_columns.length > 0

    if (!hasOperation) {
      setError('Select at least one cleaning operation.')
      return
    }

    setError(null)
    setRunning(true)
    setSubmittedConfig(config)
    setResult(null)

    try {
      setResult(await cleanDataset(dataset.id, config))
      onActivity()
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Unable to clean this dataset.',
      )
      setSubmittedConfig(null)
    } finally {
      setRunning(false)
    }
  }

  async function handleExport() {
    if (!submittedConfig || exporting) return

    setError(null)
    setExporting(true)
    try {
      const blob = await downloadCleanedDataset(
        dataset.id,
        submittedConfig,
      )
      downloadBlob(blob, `${safeFileStem(dataset.filename)}-cleaned.csv`)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to download the cleaned dataset.',
      )
    } finally {
      setExporting(false)
    }
  }

  const disabled = profileLoading || running || exporting

  return (
    <section
      className="space-y-5 rounded-xl border border-line bg-white p-5 shadow-sm sm:p-6"
      aria-label="Dataset cleaning"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-brand-600">DATA CLEANING</p>
          <h2 className="mt-1 text-xl font-bold text-ink-950">
            {dataset.filename}
          </h2>
          <p className="mt-1 text-sm text-ink-500">
            Preview selected changes and download a cleaned copy. Your
            uploaded file is never overwritten.
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          disabled={running || exporting}
          className="rounded-lg border border-line px-3 py-2 text-sm disabled:opacity-50"
        >
          Close cleaning
        </button>
      </div>

      {profileLoading && (
        <p role="status" className="py-6 text-center text-sm text-ink-500">
          Loading column details…
        </p>
      )}

      {profile && (
        <>
          <fieldset disabled={disabled || result !== null} className="space-y-5">
            <legend className="font-semibold text-ink-950">
              Cleaning operations
            </legend>

            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
              {[
                {
                  label: 'Trim surrounding text whitespace',
                  checked: trimWhitespace,
                  onChange: setTrimWhitespace,
                },
                {
                  label: 'Normalize column names',
                  checked: normalizeColumnNames,
                  onChange: setNormalizeColumnNames,
                },
                {
                  label: 'Remove duplicate rows',
                  checked: dropDuplicates,
                  onChange: setDropDuplicates,
                },
              ].map((option) => (
                <label
                  key={option.label}
                  className="flex items-center gap-2 rounded-lg bg-slate-50 p-3 text-sm text-ink-700"
                >
                  <input
                    type="checkbox"
                    checked={option.checked}
                    onChange={(event) => option.onChange(event.target.checked)}
                  />
                  {option.label}
                </label>
              ))}
            </div>

            {missingColumns.length > 0 && (
              <div className="space-y-3">
                <h3 className="text-sm font-semibold text-ink-800">
                  Missing values
                </h3>
                <div className="grid gap-3 lg:grid-cols-2">
                  {missingColumns.map((column) => (
                    <div
                      key={column.column_name}
                      className="rounded-lg border border-line p-3"
                    >
                      <p className="text-sm font-medium text-ink-800">
                        {column.column_name} ({column.missing_count} missing)
                      </p>
                      <input
                        type={isNumericColumn(column.data_type) ? 'number' : 'text'}
                        step="any"
                        value={fillValues[column.column_name] ?? ''}
                        onChange={(event) =>
                          setFillValues((values) => ({
                            ...values,
                            [column.column_name]: event.target.value,
                          }))
                        }
                        aria-label={`Fill missing values in ${column.column_name}`}
                        placeholder="Optional replacement value"
                        className="mt-2 w-full rounded-lg border border-line px-3 py-2 text-sm"
                      />
                      <label className="mt-3 flex items-center gap-2 text-sm text-ink-600">
                        <input
                          type="checkbox"
                          checked={dropMissingRows.includes(column.column_name)}
                          onChange={(event) =>
                            toggleColumn(
                              dropMissingRows,
                              setDropMissingRows,
                              column.column_name,
                              event.target.checked,
                            )
                          }
                        />
                        Remove rows missing this value
                      </label>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="grid gap-5 lg:grid-cols-2">
              <div>
                <h3 className="text-sm font-semibold text-ink-800">
                  Convert column types
                </h3>
                <div className="mt-2 space-y-2">
                  {profile.columns.map((column) => (
                    <label
                      key={column.column_name}
                      className="flex items-center justify-between gap-3 text-sm"
                    >
                      <span className="truncate text-ink-700">
                        {column.column_name}
                      </span>
                      <select
                        value={typeConversions[column.column_name] ?? ''}
                        onChange={(event) =>
                          setTypeConversions((conversions) => {
                            const next = { ...conversions }
                            const conversion = TYPE_CONVERSIONS.find(
                              ([value]) => value === event.target.value,
                            )?.[0]
                            if (conversion) {
                              next[column.column_name] = conversion
                            } else {
                              delete next[column.column_name]
                            }
                            return next
                          })
                        }
                        aria-label={`Convert ${column.column_name}`}
                        className="rounded-lg border border-line bg-white px-2 py-1.5 text-xs"
                      >
                        <option value="">Keep {column.data_type}</option>
                        {TYPE_CONVERSIONS.map(([value, label]) => (
                          <option key={value} value={value}>
                            {label}
                          </option>
                        ))}
                      </select>
                    </label>
                  ))}
                </div>
              </div>

              {numericColumns.length > 0 && (
                <div>
                  <h3 className="text-sm font-semibold text-ink-800">
                    Outlier detection
                  </h3>
                  <p className="mt-1 text-xs text-ink-500">
                    Flags possible outliers using IQR. Values are not removed.
                  </p>
                  <div className="mt-2 space-y-2">
                    {numericColumns.map((column) => (
                      <label
                        key={column.column_name}
                        className="flex items-center gap-2 text-sm text-ink-700"
                      >
                        <input
                          type="checkbox"
                          checked={outlierColumns.includes(column.column_name)}
                          onChange={(event) =>
                            toggleColumn(
                              outlierColumns,
                              setOutlierColumns,
                              column.column_name,
                              event.target.checked,
                            )
                          }
                        />
                        {column.column_name}
                      </label>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </fieldset>

          <div className="flex flex-wrap justify-end gap-3">
            {result ? (
              <button
                type="button"
                onClick={() => {
                  setResult(null)
                  setSubmittedConfig(null)
                  setError(null)
                }}
                className="rounded-lg border border-line px-4 py-2.5 text-sm font-semibold"
              >
                Edit operations
              </button>
            ) : (
              <button
                type="button"
                onClick={() => void handlePreview()}
                disabled={disabled}
                className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
              >
                {running ? 'Cleaning…' : 'Preview cleaning'}
              </button>
            )}
            {result && (
              <button
                type="button"
                onClick={() => void handleExport()}
                disabled={disabled}
                className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
              >
                {exporting ? 'Preparing CSV…' : 'Download cleaned CSV'}
              </button>
            )}
          </div>
        </>
      )}

      {error && (
        <p role="alert" className="rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {running && (
        <p role="status" className="text-sm text-ink-500">
          Applying your selected operations…
        </p>
      )}

      {result && (
        <div className="space-y-4 border-t border-line pt-5">
          <div>
            <h3 className="font-semibold text-ink-950">Cleaning preview</h3>
            <p className="mt-1 text-sm text-ink-500">
              {result.original_rows.toLocaleString()} original rows ·{' '}
              {result.cleaned_rows.toLocaleString()} rows after cleaning · first
              10 rows shown
            </p>
          </div>

          {result.actions.length === 0 ? (
            <p className="rounded-lg bg-slate-50 px-4 py-3 text-sm text-ink-600">
              The selected operations did not change any values.
            </p>
          ) : (
            <ul className="space-y-2">
              {result.actions.map((action, index) => (
                <li
                  key={`${action.action}-${action.column_name ?? 'all'}-${index}`}
                  className="rounded-lg bg-slate-50 px-4 py-3 text-sm"
                >
                  <p className="font-semibold text-ink-800">
                    {action.action.replaceAll('_', ' ')} ·{' '}
                    {action.rows_affected.toLocaleString()} affected
                  </p>
                  <p className="mt-1 text-ink-600">{action.details}</p>
                </li>
              ))}
            </ul>
          )}

          {result.preview.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[560px] text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-ink-500">
                  <tr>
                    {Object.keys(result.preview[0]).map((column) => (
                      <th key={column} className="px-3 py-2 font-semibold">
                        {column}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {result.preview.map((row, rowIndex) => (
                    <tr key={rowIndex}>
                      {Object.keys(result.preview[0]).map((column) => (
                        <td key={column} className="px-3 py-2 text-ink-700">
                          {row[column] === null
                            ? '—'
                            : String(row[column] ?? '')}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </section>
  )
}
