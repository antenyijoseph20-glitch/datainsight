import { useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import type { Session } from '@supabase/supabase-js'
import { supabase } from '../lib/supabase'
import { AuthContext } from './AuthContext'

interface AuthProviderProps {
  children: ReactNode
}

export function AuthProvider({ children }: AuthProviderProps) {
  const [session, setSession] = useState<Session | null>(null)
  const [loading, setLoading] = useState(true)
  const [recoveryMode, setRecoveryMode] = useState(false)

  useEffect(() => {
    let mounted = true

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event, currentSession) => {
      if (!mounted) return

      setSession(currentSession)
      setLoading(false)

      if (event === 'PASSWORD_RECOVERY') {
        setRecoveryMode(true)
      }
    })

    supabase.auth.getSession().then(({ data, error }) => {
      if (!mounted) return

      if (error) {
        console.error(
          'Unable to retrieve authentication session:',
          error.message,
        )
      }

      setSession(data.session)
      setLoading(false)
    })

    return () => {
      mounted = false
      subscription.unsubscribe()
    }
  }, [])

  const value = useMemo(
    () => ({
      session,
      user: session?.user ?? null,
      loading,
      recoveryMode,

      signIn: async (email: string, password: string) => {
        const { error } = await supabase.auth.signInWithPassword({
          email,
          password,
        })
        return { error }
      },

      signUp: async (
        email: string,
        password: string,
        fullName: string,
      ) => {
        const { error } = await supabase.auth.signUp({
          email,
          password,
          options: {
            data: { full_name: fullName },
            emailRedirectTo: window.location.origin,
          },
        })
        return { error }
      },

      signOut: async () => {
        const { error } = await supabase.auth.signOut()
        return { error }
      },

      updateDisplayName: async (displayName: string) => {
        const { error } = await supabase.auth.updateUser({
          data: {
            display_name: displayName,
            full_name: displayName,
          },
        })
        return { error }
      },

      resetPassword: async (email: string) => {
        const { error } = await supabase.auth.resetPasswordForEmail(email, {
          redirectTo: `${window.location.origin}/`,
        })
        return { error }
      },

      updatePassword: async (password: string) => {
        const { error } = await supabase.auth.updateUser({ password })

        if (!error) {
          setRecoveryMode(false)
        }

        return { error }
      },
    }),
    [session, loading, recoveryMode],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
