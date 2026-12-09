import { useState } from 'react'
import type { FormEvent } from 'react'
import { useAuth } from './useAuth'

type AuthMode = 'signin' | 'signup' | 'forgot' | 'reset'

export default function AuthScreen() {
  const { signIn, signUp, resetPassword, updatePassword, recoveryMode } =
    useAuth()

  const [mode, setMode] = useState<AuthMode>('signin')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const activeMode = recoveryMode ? 'reset' : mode

  function changeMode(nextMode: AuthMode) {
    setMode(nextMode)
    setMessage('')
    setError('')
    setPassword('')
    setConfirmPassword('')
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setMessage('')

    try {
      if (activeMode === 'signin') {
        const result = await signIn(email.trim(), password)
        if (result.error) throw result.error
      }

      if (activeMode === 'signup') {
        if (password.length < 8) {
          throw new Error('Your password must contain at least 8 characters.')
        }

        const result = await signUp(email.trim(), password, fullName.trim())
        if (result.error) throw result.error

        setMessage(
          'Your account has been created. Check your email for a confirmation link before signing in.',
        )
        setMode('signin')
        setPassword('')
      }

      if (activeMode === 'forgot') {
        const result = await resetPassword(email.trim())
        if (result.error) throw result.error

        setMessage(
          'If an account exists for that email address, a password-reset link will be sent.',
        )
      }

      if (activeMode === 'reset') {
        if (password.length < 8) {
          throw new Error('Your new password must contain at least 8 characters.')
        }

        if (password !== confirmPassword) {
          throw new Error('Your passwords do not match.')
        }

        const result = await updatePassword(password)
        if (result.error) throw result.error

        setPassword('')
        setConfirmPassword('')
        setMessage('Your password has been updated successfully.')
        setMode('signin')
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Something went wrong. Please try again.',
      )
    } finally {
      setBusy(false)
    }
  }

  const titles: Record<AuthMode, string> = {
    signin: 'Welcome back',
    signup: 'Create your account',
    forgot: 'Reset your password',
    reset: 'Choose a new password',
  }

  const descriptions: Record<AuthMode, string> = {
    signin: 'Sign in to continue to your analytics workspace.',
    signup: 'Create an account to start working with your data.',
    forgot: 'Enter your email address to request a password-reset link.',
    reset: 'Enter and confirm your new account password.',
  }

  return (
    <main className="flex min-h-screen bg-white">
      <section className="flex w-full flex-col justify-center px-6 py-12 sm:px-12 lg:w-1/2 lg:px-20">
        <div className="mx-auto w-full max-w-md">
          <div className="mb-10 flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-600 text-xl font-bold text-white">
              D
            </div>
            <div>
              <p className="text-xl font-bold tracking-tight text-ink-950">
                DataInsight
              </p>
              <p className="text-xs text-ink-500">Analytics workspace</p>
            </div>
          </div>

          <div className="mb-8">
            <h1 className="text-3xl font-bold tracking-tight text-ink-950">
              {titles[activeMode]}
            </h1>
            <p className="mt-2 text-sm leading-6 text-ink-500">
              {descriptions[activeMode]}
            </p>
          </div>

          {message && (
            <div
              role="status"
              className="mb-5 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm leading-6 text-emerald-800"
            >
              {message}
            </div>
          )}

          {error && (
            <div
              role="alert"
              className="mb-5 rounded-lg border border-red-200 bg-red-50 p-4 text-sm leading-6 text-red-700"
            >
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            {activeMode === 'signup' && (
              <div>
                <label htmlFor="fullName" className="mb-2 block text-sm font-medium text-ink-700">
                  Full name
                </label>
                <input
                  id="fullName"
                  type="text"
                  autoComplete="name"
                  required
                  minLength={2}
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  className="w-full rounded-lg border border-line px-4 py-3 text-sm outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                  placeholder="Your full name"
                />
              </div>
            )}

            {activeMode !== 'reset' && (
              <div>
                <label htmlFor="email" className="mb-2 block text-sm font-medium text-ink-700">
                  Email address
                </label>
                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  className="w-full rounded-lg border border-line px-4 py-3 text-sm outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                  placeholder="you@example.com"
                />
              </div>
            )}

            {activeMode !== 'forgot' && (
              <div>
                <label htmlFor="password" className="mb-2 block text-sm font-medium text-ink-700">
                  {activeMode === 'reset' ? 'New password' : 'Password'}
                </label>
                <div className="relative">
                  <input
                    id="password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete={activeMode === 'signin' ? 'current-password' : 'new-password'}
                    required
                    minLength={8}
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    className="w-full rounded-lg border border-line px-4 py-3 pr-20 text-sm outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                    placeholder="At least 8 characters"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((current) => !current)}
                    className="absolute inset-y-0 right-3 text-xs font-medium text-brand-600"
                  >
                    {showPassword ? 'Hide' : 'Show'}
                  </button>
                </div>
              </div>
            )}

            {activeMode === 'reset' && (
              <div>
                <label htmlFor="confirmPassword" className="mb-2 block text-sm font-medium text-ink-700">
                  Confirm new password
                </label>
                <input
                  id="confirmPassword"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="new-password"
                  required
                  minLength={8}
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  className="w-full rounded-lg border border-line px-4 py-3 text-sm outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                  placeholder="Enter your new password again"
                />
              </div>
            )}

            {activeMode === 'signin' && (
              <div className="flex justify-end">
                <button
                  type="button"
                  onClick={() => changeMode('forgot')}
                  className="text-sm font-semibold text-brand-600 hover:text-brand-700"
                >
                  Forgot password?
                </button>
              </div>
            )}

            <button
              type="submit"
              disabled={busy}
              className="w-full rounded-lg bg-brand-600 px-5 py-3.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {busy
                ? 'Please wait...'
                : mode === 'signin'
                  ? 'Sign in'
                  : mode === 'signup'
                    ? 'Create account'
                    : mode === 'forgot'
                      ? 'Send reset link'
                      : 'Update password'}
            </button>
          </form>

          <div className="mt-7 text-center text-sm text-ink-500">
            {activeMode === 'signin' && (
              <>
                Don't have an account?{' '}
                <button
                  type="button"
                  onClick={() => changeMode('signup')}
                  className="font-semibold text-brand-600 hover:text-brand-700"
                >
                  Create account
                </button>
              </>
            )}

            {activeMode === 'signup' && (
              <>
                Already have an account?{' '}
                <button
                  type="button"
                  onClick={() => changeMode('signin')}
                  className="font-semibold text-brand-600 hover:text-brand-700"
                >
                  Sign in
                </button>
              </>
            )}

            {(mode === 'forgot' || mode === 'reset') && (
              <button
                type="button"
                onClick={() => changeMode('signin')}
                className="font-semibold text-brand-600 hover:text-brand-700"
              >
                Back to sign in
              </button>
            )}
          </div>

          <p className="mt-12 text-center text-xs text-ink-400">
            DataInsight · Understand your data. Discover your insights.
          </p>
        </div>
      </section>

      <aside className="relative hidden overflow-hidden bg-ink-950 px-12 py-16 text-white lg:flex lg:w-1/2 lg:flex-col lg:justify-center">
        <div className="absolute -right-32 -top-32 h-96 w-96 rounded-full bg-brand-600/20 blur-3xl" />
        <div className="absolute -bottom-40 -left-32 h-96 w-96 rounded-full bg-sky-500/10 blur-3xl" />

        <div className="relative mx-auto max-w-lg">
          <div className="mb-8 inline-flex rounded-full border border-white/15 bg-white/5 px-4 py-2 text-xs font-medium text-indigo-200">
            YOUR DATA. YOUR INSIGHTS.
          </div>
          <h2 className="text-4xl font-bold leading-tight tracking-tight">
            Turn complex data into clearer decisions.
          </h2>
          <p className="mt-6 text-base leading-8 text-slate-300">
            Bring your datasets together, inspect data quality, explore patterns
            and build a stronger understanding of the information that matters.
          </p>

          <div className="mt-12 grid grid-cols-2 gap-4">
            {[
              ['01', 'Upload', 'Bring your data into one workspace.'],
              ['02', 'Understand', 'Inspect structure and data quality.'],
              ['03', 'Explore', 'Discover patterns and relationships.'],
              ['04', 'Report', 'Turn results into useful insights.'],
            ].map(([number, title, description]) => (
              <div key={number} className="rounded-xl border border-white/10 bg-white/5 p-4">
                <p className="text-xs font-bold text-indigo-300">{number}</p>
                <h3 className="mt-3 text-sm font-semibold">{title}</h3>
                <p className="mt-1 text-xs leading-5 text-slate-400">{description}</p>
              </div>
            ))}
          </div>
        </div>
      </aside>
    </main>
  )
}
