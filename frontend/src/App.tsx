import { useState } from 'react'
import AuthScreen from './auth/AuthScreen'
import { useAuth } from './auth/useAuth'
import DatasetsPage from './DatasetsPage'
import SettingsPage from './SettingsPage'
import { useActivity } from './hooks/useActivity'
import { useBackendIdentity } from './hooks/useBackendIdentity'
import { useDatasets } from './hooks/useDatasets'

type Page = 'overview' | 'datasets' | 'settings'

const metrics = [
  {
    label: 'Total datasets',
    value: '0',
    note: 'Your workspace is ready',
    icon: '▤',
    color: 'bg-indigo-50 text-indigo-600',
  },
  {
    label: 'Analyses completed',
    value: '0',
    note: 'Saved analysis activity',
    icon: '⌁',
    color: 'bg-sky-50 text-sky-600',
  },
  {
    label: 'Cleaning operations',
    value: '0',
    note: 'Saved cleaning activity',
    icon: '✳',
    color: 'bg-emerald-50 text-emerald-600',
  },
  {
    label: 'Reports generated',
    value: '0',
    note: 'Saved report downloads',
    icon: '▧',
    color: 'bg-amber-50 text-amber-600',
  },
]

function App() {
  const { user, loading, recoveryMode, signOut } = useAuth()
  const backendIdentity = useBackendIdentity(user?.id)
  const datasetResult = useDatasets(user?.id)
  const activityResult = useActivity(user?.id)

  const [activePage, setActivePage] = useState<Page>('overview')
  const [uploadOpen, setUploadOpen] = useState(false)

  const displayMetrics = metrics.map((metric) => {
    if (metric.label === 'Total datasets') {
      return {
        ...metric,
        value: datasetResult.loading
          ? '...'
          : datasetResult.datasets.length.toLocaleString(),
        note: datasetResult.loading
          ? 'Loading your datasets'
          : 'Your uploaded datasets',
      }
    }

    const activityValue =
      metric.label === 'Analyses completed'
        ? activityResult.activity?.analyses_completed
        : metric.label === 'Cleaning operations'
          ? activityResult.activity?.cleaning_operations
          : activityResult.activity?.reports_generated

    return {
      ...metric,
      value: activityResult.loading
        ? '...'
        : activityValue?.toLocaleString() ?? '—',
      note: activityResult.error ?? metric.note,
    }
  })

  const displayName =
    typeof user?.user_metadata?.full_name === 'string'
      ? user.user_metadata.full_name
      : typeof user?.user_metadata?.display_name === 'string'
        ? user.user_metadata.display_name
        : user?.email ?? 'My workspace'

  const pageTitle =
    activePage === 'overview'
      ? 'Overview'
      : activePage === 'settings'
        ? 'Settings'
        : 'Datasets'

  function openDatasets(showUpload = false) {
    setActivePage('datasets')
    setUploadOpen(showUpload)
  }

  function openSettings() {
    setActivePage('settings')
    setUploadOpen(false)
  }

  async function handleSignOut() {
    const { error } = await signOut()

    if (error) {
      console.error('Unable to sign out:', error.message)
    }
  }

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-surface">
        <p className="text-sm font-medium text-ink-500">
          Loading your workspace...
        </p>
      </main>
    )
  }

  if (!user || recoveryMode) {
    return <AuthScreen />
  }

  return (
    <div className="min-h-screen bg-surface lg:flex">
      <aside className="flex w-full flex-col bg-ink-950 text-white lg:fixed lg:inset-y-0 lg:w-64">
        <div className="flex items-center gap-3 border-b border-white/10 px-6 py-5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-500 text-lg font-bold">
            D
          </div>
          <div>
            <p className="text-lg font-semibold tracking-tight">DataInsight</p>
            <p className="text-xs text-slate-400">Analytics workspace</p>
          </div>
        </div>

        <nav
          aria-label="Main navigation"
          className="flex-1 space-y-2 px-4 py-6"
        >
          <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
            Workspace
          </p>

          <button
            type="button"
            aria-current={activePage === 'overview' ? 'page' : undefined}
            onClick={() => {
              setActivePage('overview')
              setUploadOpen(false)
            }}
            className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium transition ${
              activePage === 'overview'
                ? 'bg-brand-600 text-white'
                : 'text-slate-300 hover:bg-white/10 hover:text-white'
            }`}
          >
            <span aria-hidden="true">▦</span>
            Overview
          </button>

          <button
            type="button"
            aria-current={activePage === 'datasets' ? 'page' : undefined}
            onClick={() => openDatasets()}
            className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium transition ${
              activePage === 'datasets'
                ? 'bg-brand-600 text-white'
                : 'text-slate-300 hover:bg-white/10 hover:text-white'
            }`}
          >
            <span aria-hidden="true">▤</span>
            Datasets
          </button>

          <div className="space-y-2 pt-1">
            <button
              type="button"
              onClick={() => openDatasets()}
              className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm text-slate-300 transition hover:bg-white/10 hover:text-white"
            >
              <span aria-hidden="true">⌁</span>
              Analysis
            </button>
            {[
              ['✳', 'Data cleaning'],
              ['▧', 'Reports'],
            ].map(([icon, label]) => (
              <button
                key={label}
                type="button"
                onClick={() => openDatasets()}
                className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm text-slate-300 transition hover:bg-white/10 hover:text-white"
              >
                <span aria-hidden="true">{icon}</span>
                {label}
              </button>
            ))}
          </div>

          <p className="mb-3 mt-9 px-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
            Preferences
          </p>

          <button
            type="button"
            aria-current={activePage === 'settings' ? 'page' : undefined}
            onClick={openSettings}
            className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm transition ${
              activePage === 'settings'
                ? 'bg-brand-600 text-white'
                : 'text-slate-300 hover:bg-white/10 hover:text-white'
            }`}
          >
            <span aria-hidden="true">⚙</span>
            Settings
          </button>
        </nav>

        <div className="m-4 rounded-xl border border-white/10 bg-white/5 p-4">
          <p className="text-sm font-medium">Your data, your insights.</p>
          <p className="mt-1 text-xs leading-5 text-slate-400">
            A workspace for understanding, cleaning and transforming data.
          </p>
        </div>
      </aside>

      <main className="min-w-0 flex-1 lg:ml-64">
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-line bg-white px-5 py-4 sm:px-8">
          <div>
            <p className="text-sm text-ink-500">
              Workspace / {pageTitle}
            </p>

            {backendIdentity.error ? (
              <p className="mt-1 text-xs text-red-600" role="status">
                Backend verification failed: {backendIdentity.error}
              </p>
            ) : backendIdentity.user ? (
              <p className="mt-1 text-xs text-emerald-600" role="status">
                Backend identity verified
              </p>
            ) : (
              <p className="mt-1 text-xs text-ink-400" role="status">
                Verifying backend identity...
              </p>
            )}
          </div>

          <div className="flex items-center gap-3">
            <div
              className="flex h-9 w-9 items-center justify-center rounded-full bg-brand-100 text-sm font-semibold text-brand-700"
              aria-label={`Signed in as ${displayName}`}
            >
              {displayName.charAt(0).toUpperCase()}
            </div>

            <span className="hidden max-w-48 truncate text-sm font-medium text-ink-700 sm:block">
              {displayName}
            </span>

            <button
              type="button"
              onClick={() => void handleSignOut()}
              className="rounded-lg border border-line px-3 py-2 text-sm font-medium text-ink-700 transition hover:bg-slate-50"
            >
              Sign out
            </button>
          </div>
        </header>

        {activePage === 'datasets' ? (
          <DatasetsPage
            datasets={datasetResult.datasets}
            loading={datasetResult.loading}
            error={datasetResult.error}
            onRetry={datasetResult.retry}
            uploadOpen={uploadOpen}
            onUploadOpen={() => setUploadOpen(true)}
            onUploadClose={() => setUploadOpen(false)}
            onUploaded={datasetResult.retry}
            onActivity={activityResult.retry}
          />
        ) : activePage === 'settings' ? (
          <SettingsPage />
        ) : (
          <div className="mx-auto max-w-7xl space-y-8 px-5 py-8 sm:px-8">
            <section className="flex flex-col justify-between gap-5 sm:flex-row sm:items-center">
              <div>
                <p className="text-sm font-medium text-brand-600">
                  DATA WORKSPACE
                </p>
                <h1 className="mt-2 text-2xl font-bold tracking-tight text-ink-950 sm:text-3xl">
                  Welcome to DataInsight
                </h1>
                <p className="mt-2 max-w-2xl text-sm leading-6 text-ink-500">
                  Explore your data, discover patterns and turn information
                  into meaningful insights.
                </p>
              </div>

              <button
                type="button"
                onClick={() => openDatasets(true)}
                className="inline-flex items-center justify-center gap-2 self-start rounded-lg bg-brand-600 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-700"
              >
                <span aria-hidden="true">＋</span>
                Upload dataset
              </button>
            </section>

            <section
              aria-label="Workspace statistics"
              className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"
            >
              {displayMetrics.map((metric) => (
                <article
                  key={metric.label}
                  className="rounded-xl border border-line bg-white p-5 shadow-sm"
                >
                  <div className="flex items-center justify-between">
                    <p className="text-sm font-medium text-ink-500">
                      {metric.label}
                    </p>
                    <span
                      className={`flex h-10 w-10 items-center justify-center rounded-lg text-lg ${metric.color}`}
                      aria-hidden="true"
                    >
                      {metric.icon}
                    </span>
                  </div>
                  <p className="mt-5 text-3xl font-bold tracking-tight text-ink-950">
                    {metric.value}
                  </p>
                  <p className="mt-1 text-xs text-ink-400">{metric.note}</p>
                </article>
              ))}
            </section>

            <section className="grid gap-6 xl:grid-cols-3">
              <article className="rounded-xl border border-line bg-white p-6 shadow-sm xl:col-span-2">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h2 className="font-semibold text-ink-950">
                      Analysis activity
                    </h2>
                    <p className="mt-1 text-sm text-ink-500">
                      Your recent data analysis activity
                    </p>
                  </div>
                  <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-ink-500">
                    Activity overview
                  </span>
                </div>

                {activityResult.loading ? (
                  <p className="flex min-h-56 items-center justify-center text-sm text-ink-500">
                    Loading recent activity…
                  </p>
                ) : activityResult.error ? (
                  <div className="flex min-h-56 flex-col items-center justify-center text-center">
                    <p role="alert" className="text-sm text-red-600">
                      {activityResult.error}
                    </p>
                    <button
                      type="button"
                      onClick={activityResult.retry}
                      className="mt-3 text-sm font-semibold text-brand-600"
                    >
                      Try again
                    </button>
                  </div>
                ) : !activityResult.activity?.recent_activity.length ? (
                  <div className="flex min-h-56 flex-col items-center justify-center py-8 text-center">
                    <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50 text-2xl text-brand-600">
                      ⌁
                    </div>
                    <h3 className="mt-4 text-sm font-semibold text-ink-700">
                      No activity yet
                    </h3>
                    <p className="mt-2 max-w-sm text-sm leading-6 text-ink-500">
                      Analyze, clean, or generate a report for one of your
                      datasets to see it here.
                    </p>
                  </div>
                ) : (
                  <ol className="mt-5 divide-y divide-line">
                    {activityResult.activity.recent_activity.map((item) => (
                      <li
                        key={item.id}
                        className="flex flex-wrap items-center justify-between gap-3 py-3"
                      >
                        <div>
                          <p className="text-sm font-medium text-ink-800">
                            {item.description}
                          </p>
                          <p className="mt-1 text-xs text-ink-500">
                            {item.dataset_name}
                          </p>
                        </div>
                        <time
                          dateTime={item.created_at}
                          className="text-xs text-ink-400"
                        >
                          {new Intl.DateTimeFormat(undefined, {
                            dateStyle: 'medium',
                            timeStyle: 'short',
                          }).format(new Date(item.created_at))}
                        </time>
                      </li>
                    ))}
                  </ol>
                )}
              </article>

              <article className="rounded-xl border border-line bg-white p-6 shadow-sm">
                <h2 className="font-semibold text-ink-950">Quick start</h2>
                <p className="mt-1 text-sm text-ink-500">
                  Start working with your data.
                </p>

                <div className="mt-6 space-y-5">
                  {[
                    ['01', 'Upload a dataset', 'Bring in a CSV or Excel file.'],
                    ['02', 'Inspect your data', 'Review columns and data quality.'],
                    ['03', 'Generate insights', 'Explore patterns and results.'],
                  ].map(([number, title, description]) => (
                    <div key={number} className="flex gap-3">
                      <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-brand-50 text-xs font-bold text-brand-700">
                        {number}
                      </span>
                      <div>
                        <h3 className="text-sm font-semibold text-ink-700">
                          {title}
                        </h3>
                        <p className="mt-1 text-xs leading-5 text-ink-500">
                          {description}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              </article>
            </section>

            <section className="overflow-hidden rounded-xl border border-line bg-white shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-6 py-5">
                <div>
                  <h2 className="font-semibold text-ink-950">
                    Recent datasets
                  </h2>
                  <p className="mt-1 text-sm text-ink-500">
                    Your uploaded files will appear here.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => openDatasets()}
                  className="text-sm font-semibold text-brand-600 transition hover:text-brand-700"
                >
                  View all
                </button>
              </div>

              <div className="divide-y divide-line">
                {datasetResult.loading ? (
                  <p className="px-6 py-10 text-center text-sm text-ink-500">
                    Loading your datasets...
                  </p>
                ) : datasetResult.error ? (
                  <div className="px-6 py-8 text-center">
                    <p className="text-sm text-red-600" role="alert">
                      {datasetResult.error}
                    </p>
                    <button
                      type="button"
                      onClick={datasetResult.retry}
                      className="mt-3 text-sm font-semibold text-brand-600 hover:text-brand-700"
                    >
                      Try again
                    </button>
                  </div>
                ) : datasetResult.datasets.length === 0 ? (
                  <div className="px-6 py-10 text-center">
                    <p className="text-sm font-semibold text-ink-700">
                      No datasets yet
                    </p>
                    <p className="mt-2 text-sm text-ink-500">
                      Your uploaded datasets will appear here.
                    </p>
                  </div>
                ) : (
                  datasetResult.datasets.map((dataset) => {
                    const format = dataset.file_format.toLowerCase()
                    const appearance =
                      format === 'csv'
                        ? 'bg-indigo-50 text-indigo-700'
                        : 'bg-emerald-50 text-emerald-700'

                    const updated = new Intl.DateTimeFormat(undefined, {
                      dateStyle: 'medium',
                      timeStyle: 'short',
                    }).format(new Date(dataset.created_at))

                    const details = [
                      format.toUpperCase(),
                      dataset.row_count === null
                        ? 'Rows unavailable'
                        : `${dataset.row_count.toLocaleString()} rows`,
                      dataset.column_count === null
                        ? null
                        : `${dataset.column_count.toLocaleString()} columns`,
                      `Added ${updated}`,
                    ]
                      .filter(Boolean)
                      .join(' · ')

                    return (
                      <div
                        key={dataset.id}
                        className="flex flex-wrap items-center justify-between gap-4 px-6 py-4"
                      >
                        <div className="flex min-w-0 items-center gap-3">
                          <span
                            className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-xs font-bold ${appearance}`}
                          >
                            {format.toUpperCase().slice(0, 4)}
                          </span>
                          <div className="min-w-0">
                            <p className="truncate text-sm font-semibold text-ink-700">
                              {dataset.filename}
                            </p>
                            <p className="mt-1 text-xs text-ink-400">
                              {details}
                            </p>
                          </div>
                        </div>
                        <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium capitalize text-emerald-700">
                          {dataset.status}
                        </span>
                      </div>
                    )
                  })
                )}
              </div>

              <div className="border-t border-line px-6 py-4">
                <p className="text-xs text-ink-400">
                  Showing datasets saved in your DataInsight workspace.
                </p>
              </div>
            </section>

            <footer className="border-t border-line py-5 text-center text-xs text-ink-400">
              DataInsight · Understand your data. Discover your insights.
            </footer>
          </div>
        )}
      </main>
    </div>
  )
}

export default App
