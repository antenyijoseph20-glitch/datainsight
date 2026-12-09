import AuthScreen from './auth/AuthScreen'
import { useAuth } from './auth/useAuth'

const datasets = [
  {
    name: 'Sales Performance Q4.csv',
    detail: 'CSV · 2,450 rows · Updated today',
    status: 'Ready',
    initials: 'CS',
    color: 'bg-indigo-50 text-indigo-700',
  },
  {
    name: 'Customer Feedback.xlsx',
    detail: 'XLSX · 840 rows · Updated yesterday',
    status: 'Ready',
    initials: 'CF',
    color: 'bg-emerald-50 text-emerald-700',
  },
  {
    name: 'Inventory Records.csv',
    detail: 'CSV · 1,280 rows · Updated 3 days ago',
    status: 'Ready',
    initials: 'IR',
    color: 'bg-amber-50 text-amber-700',
  },
]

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
    note: 'Analysis history will appear here',
    icon: '⌁',
    color: 'bg-sky-50 text-sky-600',
  },
  {
    label: 'Cleaning operations',
    value: '0',
    note: 'Track your data preparation',
    icon: '✳',
    color: 'bg-emerald-50 text-emerald-600',
  },
  {
    label: 'Reports generated',
    value: '0',
    note: 'Your reports will appear here',
    icon: '▧',
    color: 'bg-amber-50 text-amber-600',
  },
]

function App() {
  const { user, loading, recoveryMode, signOut } = useAuth()

  const displayName =
    typeof user?.user_metadata?.full_name === 'string'
      ? user.user_metadata.full_name
      : user?.email ?? 'My workspace'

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

        <nav aria-label="Main navigation" className="flex-1 space-y-2 px-4 py-6">
          <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
            Workspace
          </p>

          <a
            href="#overview"
            aria-current="page"
            className="flex items-center gap-3 rounded-lg bg-brand-600 px-3 py-2.5 text-sm font-medium text-white"
          >
            <span aria-hidden="true">▦</span>
            Overview
          </a>

          <a
            href="#datasets"
            className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-slate-300 transition hover:bg-white/10 hover:text-white"
          >
            <span aria-hidden="true">▤</span>
            Datasets
          </a>

          <a
            href="#analysis"
            className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-slate-300 transition hover:bg-white/10 hover:text-white"
          >
            <span aria-hidden="true">⌁</span>
            Analysis
          </a>

          <a
            href="#cleaning"
            className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-slate-300 transition hover:bg-white/10 hover:text-white"
          >
            <span aria-hidden="true">✳</span>
            Data cleaning
          </a>

          <a
            href="#reports"
            className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-slate-300 transition hover:bg-white/10 hover:text-white"
          >
            <span aria-hidden="true">▧</span>
            Reports
          </a>

          <p className="mb-3 mt-9 px-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
            Preferences
          </p>

          <a
            href="#settings"
            className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-slate-300 transition hover:bg-white/10 hover:text-white"
          >
            <span aria-hidden="true">⚙</span>
            Settings
          </a>
        </nav>

        <div className="m-4 rounded-xl border border-white/10 bg-white/5 p-4">
          <p className="text-sm font-medium">Your data, your insights.</p>
          <p className="mt-1 text-xs leading-5 text-slate-400">
            A workspace for understanding, cleaning and transforming data.
          </p>
        </div>
      </aside>

      <main id="overview" className="min-w-0 flex-1 lg:ml-64">
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-line bg-white px-5 py-4 sm:px-8">
          <div>
            <p className="text-sm text-ink-500">Workspace / Overview</p>
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              aria-label="Notifications"
              className="flex h-10 w-10 items-center justify-center rounded-lg border border-line text-ink-500 transition hover:bg-slate-50"
            >
              ♧
            </button>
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
                Explore your data, discover patterns and turn information into
                meaningful insights.
              </p>
            </div>

            <button
              type="button"
              className="inline-flex items-center justify-center gap-2 self-start rounded-lg bg-brand-600 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-700"
            >
              <span aria-hidden="true">＋</span>
              Upload dataset
            </button>
          </section>

          <section aria-label="Workspace statistics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {metrics.map((metric) => (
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

              <div className="flex min-h-56 flex-col items-center justify-center py-8 text-center">
                <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50 text-2xl text-brand-600">
                  ⌁
                </div>
                <h3 className="mt-4 text-sm font-semibold text-ink-700">
                  Your analysis activity will appear here
                </h3>
                <p className="mt-2 max-w-sm text-sm leading-6 text-ink-500">
                  Upload a dataset and run your first analysis to start building
                  your activity history.
                </p>
              </div>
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

          <section
            id="datasets"
            className="overflow-hidden rounded-xl border border-line bg-white shadow-sm"
          >
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-6 py-5">
              <div>
                <h2 className="font-semibold text-ink-950">Recent datasets</h2>
                <p className="mt-1 text-sm text-ink-500">
                  Your uploaded files will appear here.
                </p>
              </div>
              <button
                type="button"
                className="text-sm font-semibold text-brand-600 transition hover:text-brand-700"
              >
                View all
              </button>
            </div>

            <div className="divide-y divide-line">
              {datasets.map((dataset) => (
                <div
                  key={dataset.name}
                  className="flex flex-wrap items-center justify-between gap-4 px-6 py-4"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <span
                      className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-xs font-bold ${dataset.color}`}
                    >
                      {dataset.initials}
                    </span>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-semibold text-ink-700">
                        {dataset.name}
                      </p>
                      <p className="mt-1 text-xs text-ink-400">
                        {dataset.detail}
                      </p>
                    </div>
                  </div>
                  <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
                    {dataset.status}
                  </span>
                </div>
              ))}
            </div>

            <div className="border-t border-line px-6 py-4">
              <p className="text-xs text-ink-400">
                Sample interface content only. Live dataset records will be
                connected to your backend later.
              </p>
            </div>
          </section>

          <footer className="border-t border-line py-5 text-center text-xs text-ink-400">
            DataInsight · Understand your data. Discover your insights.
          </footer>
        </div>
      </main>
    </div>
  )
}

export default App
