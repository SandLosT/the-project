import { useNavigate } from 'react-router-dom'
import { useAuth } from '@/context/AuthContext'
import { Zap, LogOut, LayoutDashboard } from 'lucide-react'
import { Button } from '@/components/ui/button'

/**
 * DashboardPage — placeholder for Phase 6 (Fase 6).
 * Provides a stable authenticated landing so the onboarding flow has
 * a confirmed destination and the router ProtectedRoute is exercised.
 */
export default function DashboardPage() {
  const { user, signOut } = useAuth()
  const navigate = useNavigate()

  async function handleSignOut() {
    await signOut()
    navigate('/auth', { replace: true })
  }

  return (
    <div className="min-h-screen bg-surface-0">

      {/* Top bar */}
      <header className="border-b border-surface-100 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand">
              <Zap className="h-4 w-4 text-white" strokeWidth={2.5} />
            </div>
            <span className="text-small font-semibold text-surface-900 tracking-tight">
              Guardian
            </span>
          </div>

          <div className="flex items-center gap-3">
            <span className="hidden sm:block text-caption text-surface-500 truncate max-w-[200px]">
              {user?.email}
            </span>
            <Button variant="ghost" size="sm" onClick={handleSignOut} className="gap-1.5 text-surface-600">
              <LogOut className="h-3.5 w-3.5" />
              Sair
            </Button>
          </div>
        </div>
      </header>

      {/* Content */}
      <main className="mx-auto max-w-5xl px-6 py-16 flex flex-col items-center text-center gap-6">

        <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-surface-200 bg-white shadow-subtle">
          <LayoutDashboard className="h-6 w-6 text-surface-500" />
        </div>

        <div>
          <h1 className="text-heading text-surface-900">Dashboard em construção</h1>
          <p className="mt-2 text-small text-surface-500 max-w-sm">
            Fase 5 concluída — assistente criado com sucesso.
            O dashboard completo (KPIs, feed em tempo real, conversas) chega na Fase 6.
          </p>
        </div>

        <Button
          variant="outline"
          onClick={() => navigate('/onboarding')}
          className="mt-2"
        >
          Criar outro assistente
        </Button>

      </main>
    </div>
  )
}
