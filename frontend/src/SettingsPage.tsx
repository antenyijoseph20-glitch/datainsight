import { useState } from 'react'
import { useAuth } from './auth/useAuth'

export default function SettingsPage() {
  const { user, updateDisplayName, updatePassword } = useAuth()
  const currentName =
    typeof user?.user_metadata?.full_name === 'string'
      ? user.user_metadata.full_name
      : typeof user?.user_metadata?.display_name === 'string'
        ? user.user_metadata.display_name
        : ''

  const [displayName, setDisplayName] = useState(currentName)
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [savingProfile, setSavingProfile] = useState(false)
  const [savingPassword, setSavingPassword] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function saveProfile() {
    const trimmedName = displayName.trim()
    if (trimmedName.length < 2) {
      setError('Your display name must contain at least 2 characters.')
      setMessage('')
      return
    }

    setSavingProfile(true)
    setMessage('')
    setError('')
    try {
      const { error: updateError } = await updateDisplayName(trimmedName)
      if (updateError) throw updateError
      setMessage('Your display name was updated.')
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to update your display name.',
      )
    } finally {
      setSavingProfile(false)
    }
  }

  async function savePassword() {
    if (newPassword.length < 8) {
      setError('Your new password must contain at least 8 characters.')
      setMessage('')
      return
    }
    if (newPassword !== confirmPassword) {
      setError('Your passwords do not match.')
      setMessage('')
      return
    }

    setSavingPassword(true)
    setMessage('')
    setError('')
    try {
      const { error: updateError } = await updatePassword(newPassword)
      if (updateError) throw updateError
      setNewPassword('')
      setConfirmPassword('')
      setMessage('Your password was updated.')
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Unable to update your password.',
      )
    } finally {
      setSavingPassword(false)
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-7 px-5 py-8 sm:px-8">
      <section>
        <p className="text-sm font-medium text-brand-600">PREFERENCES</p>
        <h1 className="mt-2 text-2xl font-bold tracking-tight text-ink-950 sm:text-3xl">
          Account settings
        </h1>
        <p className="mt-2 text-sm leading-6 text-ink-500">
          Manage the profile details and password for your DataInsight account.
        </p>
      </section>

      {message && (
        <p
          role="status"
          className="rounded-lg bg-emerald-50 px-4 py-3 text-sm text-emerald-800"
        >
          {message}
        </p>
      )}
      {error && (
        <p
          role="alert"
          className="rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          {error}
        </p>
      )}

      <section className="rounded-xl border border-line bg-white p-5 shadow-sm sm:p-6">
        <h2 className="font-semibold text-ink-950">Profile</h2>
        <p className="mt-1 text-sm text-ink-500">
          Your email address is managed by your sign-in provider.
        </p>
        <label
          htmlFor="accountEmail"
          className="mt-5 block text-sm font-medium text-ink-700"
        >
          Email address
        </label>
        <input
          id="accountEmail"
          type="email"
          readOnly
          value={user?.email ?? ''}
          className="mt-2 w-full rounded-lg border border-line bg-slate-50 px-3 py-2.5 text-sm text-ink-500"
        />
        <label
          htmlFor="displayName"
          className="mt-5 block text-sm font-medium text-ink-700"
        >
          Display name
        </label>
        <input
          id="displayName"
          type="text"
          minLength={2}
          maxLength={120}
          value={displayName}
          onChange={(event) => setDisplayName(event.target.value)}
          className="mt-2 w-full rounded-lg border border-line px-3 py-2.5 text-sm"
        />
        <button
          type="button"
          onClick={() => void saveProfile()}
          disabled={savingProfile}
          className="mt-4 rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
        >
          {savingProfile ? 'Saving…' : 'Save profile'}
        </button>
      </section>

      <section className="rounded-xl border border-line bg-white p-5 shadow-sm sm:p-6">
        <h2 className="font-semibold text-ink-950">Change password</h2>
        <p className="mt-1 text-sm text-ink-500">
          Choose a password with at least 8 characters.
        </p>
        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <label className="text-sm font-medium text-ink-700">
            New password
            <input
              type="password"
              autoComplete="new-password"
              minLength={8}
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
              className="mt-2 w-full rounded-lg border border-line px-3 py-2.5 text-sm"
            />
          </label>
          <label className="text-sm font-medium text-ink-700">
            Confirm password
            <input
              type="password"
              autoComplete="new-password"
              minLength={8}
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              className="mt-2 w-full rounded-lg border border-line px-3 py-2.5 text-sm"
            />
          </label>
        </div>
        <button
          type="button"
          onClick={() => void savePassword()}
          disabled={savingPassword}
          className="mt-4 rounded-lg border border-line px-4 py-2.5 text-sm font-semibold text-ink-700 disabled:opacity-50"
        >
          {savingPassword ? 'Updating…' : 'Update password'}
        </button>
      </section>
    </div>
  )
}
