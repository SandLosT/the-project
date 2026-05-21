import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { supabase } from '@/lib/supabase'
import { useAuth } from '@/context/AuthContext'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { CheckCircle, AlertCircle, Zap } from 'lucide-react'

export default function AuthPage() {
  const { user } = useAuth()
  const navigate = useNavigate()

  const [email, setEmail]   = useState('')
  const [status, setStatus] = useState('idle') // 'idle' | 'loading' | 'sent' | 'error'
  const [errorMsg, setErrorMsg] = useState('')

  useEffect(() => {
    if (user) navigate('/dashboard', { replace: true })
  }, [user, navigate])

  async function handleSubmit(e) {
    e.preventDefault()
    if (!email.trim()) return

    setStatus('loading')
    setErrorMsg('')

    const { error } = await supabase.auth.signInWithOtp({
      email: email.trim().toLowerCase(),
      options: {
        emailRedirectTo: `${window.location.origin}/dashboard`,
      },
    })

    if (error) {
      setStatus('error')
      setErrorMsg(error.message)
    } else {
      setStatus('sent')
    }
  }

  return (
    <div className="min-h-screen bg-surface-0 flex flex-col items-center justify-center px-4">

      {/* Brand mark */}
      <div className="mb-10 flex flex-col items-center gap-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand">
          <Zap className="h-6 w-6 text-white" strokeWidth={2.5} />
        </div>
        <span className="text-subheading font-semibold text-surface-900 tracking-tight">
          Guardian
        </span>
      </div>

      {/* Card — single border, no shadow abuse */}
      <div className="w-full max-w-sm rounded-xl border border-surface-100 bg-white px-8 py-10">

        {status === 'sent' ? (
          <SentState email={email} onReset={() => { setStatus('idle'); setEmail('') }} />
        ) : (
          <>
            <div className="mb-8">
              <h1 className="text-heading text-surface-900">
                Bem-vindo de volta
              </h1>
              <p className="mt-1.5 text-small text-surface-500">
                Enviaremos um link mágico para o seu e-mail. Sem senha.
              </p>
            </div>

            <form onSubmit={handleSubmit} className="flex flex-col gap-5">
              <div className="field">
                <Label htmlFor="email">E-mail</Label>
                <Input
                  id="email"
                  type="email"
                  placeholder="voce@exemplo.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  autoFocus
                  autoComplete="email"
                />
              </div>

              {status === 'error' && (
                <div className="flex items-start gap-2 rounded-md bg-red-50 px-3 py-2.5 text-caption text-red-700">
                  <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  <span>{errorMsg || 'Algo deu errado. Tente novamente.'}</span>
                </div>
              )}

              <Button
                type="submit"
                size="lg"
                className="w-full"
                disabled={status === 'loading' || !email.trim()}
              >
                {status === 'loading' ? (
                  <>
                    <span className="h-4 w-4 rounded-full border-2 border-white border-t-transparent animate-spin" />
                    Enviando…
                  </>
                ) : (
                  'Enviar link mágico'
                )}
              </Button>
            </form>

            <p className="mt-6 text-center text-caption text-surface-500">
              Não tem conta?{' '}
              <a
                href="mailto:suporte@guardian.app"
                className="font-medium text-brand hover:text-brand-hover transition-colors"
              >
                Entre em contato
              </a>
            </p>
          </>
        )}
      </div>

      <p className="mt-8 text-caption text-surface-300">
        Guardian © {new Date().getFullYear()}
      </p>
    </div>
  )
}

function SentState({ email, onReset }) {
  return (
    <div className="flex flex-col items-center gap-4 py-2 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-brand-muted">
        <CheckCircle className="h-6 w-6 text-brand" />
      </div>
      <div>
        <p className="text-subheading font-medium text-surface-900">Link enviado!</p>
        <p className="mt-2 text-small text-surface-500">
          Verifique sua caixa de entrada em{' '}
          <span className="font-medium text-surface-700">{email}</span>.
          <br />O link expira em 1 hora.
        </p>
      </div>
      <button
        type="button"
        onClick={onReset}
        className="mt-2 text-small text-brand hover:text-brand-hover font-medium transition-colors"
      >
        Usar outro e-mail
      </button>
    </div>
  )
}
