import { useNavigate } from 'react-router-dom'
import { useAuth } from '@/context/AuthContext'
import { Button } from '@/components/ui/button'
import { Zap, Play, ShoppingCart, CalendarDays, Truck, ChevronRight } from 'lucide-react'

// ─── Root ─────────────────────────────────────────────────────────────────────

export default function LandingPage() {
  const { user, tenant, loading } = useAuth()
  const navigate = useNavigate()

  /**
   * Smart CTA handler — waits for both the session AND the tenant check to
   * resolve before deciding where to send the user. While `loading` is true
   * the click is a no-op, which prevents the 409 race condition where the app
   * starts a POST /api/v1/tenants before knowing the tenant already exists.
   *
   * Decision tree:
   *   loading        → ignore (auth + tenant check still in flight)
   *   no user        → /auth  (unauthenticated)
   *   user + tenant  → /dashboard  (returning user — already onboarded)
   *   user, no tenant → /onboarding (new user — needs to create their tenant)
   */
  function handleCta() {
    if (loading) return
    if (!user)  { navigate('/auth');        return }
    if (tenant) { navigate('/dashboard');   return }
    navigate('/onboarding')
  }

  return (
    <div className="min-h-screen bg-surface-0">
      <LandingHeader user={user} loading={loading} onCta={handleCta} />
      <HeroSection loading={loading} onCta={handleCta} />
      <VideoSection />
      <SimulatorSection />
      <PillarsSection />
      <FinalCtaSection user={user} loading={loading} onCta={handleCta} />
      <SiteFooter />
    </div>
  )
}

// ─── Header ───────────────────────────────────────────────────────────────────

function LandingHeader({ user, loading, onCta }) {
  return (
    <header className="sticky top-0 z-10 border-b border-surface-100 bg-white">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand">
            <Zap className="h-4 w-4 text-white" strokeWidth={2.5} />
          </div>
          <span className="text-small font-semibold text-surface-900 tracking-tight">
            Guardian
          </span>
        </div>

        <div className="flex items-center gap-2">
          {user ? (
            // Disable while tenant check is in flight — prevents premature navigation
            <Button size="sm" onClick={onCta} disabled={loading}>
              {loading ? 'Carregando…' : 'Ir para o painel'}
            </Button>
          ) : (
            <>
              <Button variant="ghost" size="sm" onClick={onCta}>
                Entrar
              </Button>
              <Button size="sm" onClick={onCta}>
                Começar grátis
              </Button>
            </>
          )}
        </div>
      </div>
    </header>
  )
}

// ─── Hero ─────────────────────────────────────────────────────────────────────

function HeroSection({ loading, onCta }) {
  return (
    <section className="border-b border-surface-100 bg-white">
      <div className="mx-auto max-w-3xl px-6 py-24 text-center md:py-32">
        {/* Eyebrow pill — border + surface bg, NOT Clarity Green */}
        <div className="mb-8 inline-flex items-center gap-2 rounded-full border border-surface-100 bg-surface-0 px-4 py-1.5">
          <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-brand" />
          <span className="text-caption text-surface-500">
            IA para WhatsApp Business no Brasil
          </span>
        </div>

        {/* Heading — clamp beyond system display to satisfy "massive" requirement */}
        <h1
          className="font-semibold text-surface-900"
          style={{
            fontSize: 'clamp(2.25rem, 5vw, 3.5rem)',
            lineHeight: 1.1,
            letterSpacing: '-0.025em',
          }}
        >
          Seu negócio no WhatsApp{' '}
          <br className="hidden sm:block" />
          com inteligência artificial de verdade
        </h1>

        {/* Subtext */}
        <p className="mx-auto mt-6 max-w-xl text-body text-surface-500">
          Agentes de IA em tempo real, integrados ao seu catálogo, cobrança automática via PIX e agendamentos — tudo numa única plataforma.
        </p>

        {/* CTA cluster */}
        <div className="mt-10 flex flex-col items-center gap-3">
          <Button size="lg" onClick={onCta} disabled={loading} className="gap-2 px-8">
            Criar meu assistente grátis
            <ChevronRight className="h-4 w-4" />
          </Button>
          <p className="text-caption text-surface-400">
            Sem cartão de crédito · Configuração em 2 minutos · Cancele quando quiser
          </p>
        </div>
      </div>
    </section>
  )
}

// ─── Video Section ────────────────────────────────────────────────────────────

function VideoSection() {
  return (
    <section className="bg-surface-0">
      <div className="mx-auto max-w-4xl px-6 py-20 md:py-24">
        <div className="mb-12 text-center">
          <p className="mb-3 text-caption font-medium uppercase tracking-widest text-surface-400">
            Demonstração
          </p>
          <h2
            className="text-heading font-semibold text-surface-900"
            style={{ letterSpacing: '-0.015em' }}
          >
            Veja o Guardian em ação
          </h2>
        </div>

        {/* Placeholder — dark container with play overlay */}
        <div className="group relative aspect-video cursor-pointer overflow-hidden rounded-xl border border-surface-200 bg-surface-800">
          <div className="absolute inset-0 bg-gradient-to-br from-surface-800/90 to-surface-900" />

          {/* Corner frame accents */}
          <div className="absolute left-6 top-6 h-8 w-8 rounded-tl border-l-2 border-t-2 border-white/10" />
          <div className="absolute bottom-6 right-6 h-8 w-8 rounded-br border-b-2 border-r-2 border-white/10" />

          {/* Play button */}
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="flex h-16 w-16 items-center justify-center rounded-full border border-white/20 bg-white/10 transition-colors duration-150 group-hover:bg-white/20">
              <Play className="ml-0.5 h-6 w-6 text-white" fill="currentColor" />
            </div>
          </div>
        </div>

        <p className="mt-5 text-center text-caption text-surface-400">
          Assista: Crie sua atendente e configure seu catálogo em menos de 2 minutos
        </p>
      </div>
    </section>
  )
}

// ─── WhatsApp Simulator ───────────────────────────────────────────────────────

const CHAT_MESSAGES = [
  {
    type: 'customer',
    text: 'Oi! Tem açaí 500ml disponível? E posso agendar entrega pra amanhã às 10h?',
    time: '14:22',
  },
  {
    type: 'ai',
    text: 'Olá! 👋 Temos sim — 14 unidades\nAmanhã às 10h está livre ✅\n\n• 1× Açaí 500ml — R$ 22,90\nTotal: R$ 22,90\n\nGero o link PIX?',
    time: '14:22',
  },
  {
    type: 'customer',
    text: 'Pode ser! 🙌',
    time: '14:23',
  },
  {
    type: 'ai',
    text: 'Pedido confirmado 🎉\n\n🔗 pix.guardian.app/p/7x2k\n⏱ Expira em 30 min\n\nTe aviso quando o pagamento cair!',
    time: '14:23',
  },
]

function SimulatorSection() {
  return (
    <section className="border-y border-surface-100 bg-white">
      <div className="mx-auto max-w-5xl px-6 py-20 md:py-24">
        <div className="mb-12 text-center">
          <p className="mb-3 text-caption font-medium uppercase tracking-widest text-surface-400">
            Simulação
          </p>
          <h2
            className="text-heading font-semibold text-surface-900"
            style={{ letterSpacing: '-0.015em' }}
          >
            O que seu cliente vê no WhatsApp
          </h2>
          <p className="mx-auto mt-3 max-w-lg text-small text-surface-500">
            A IA responde em segundos, consulta estoque, reserva horário e gera o link PIX — sem precisar de um atendente humano.
          </p>
        </div>

        <div className="flex flex-col items-center gap-12 lg:flex-row lg:items-center lg:justify-center lg:gap-20">
          <PhoneMockup />
          <SimulatorCapabilities />
        </div>
      </div>
    </section>
  )
}

function PhoneMockup() {
  return (
    <div className="w-64 shrink-0">
      <div
        className="overflow-hidden bg-surface-900 shadow-card"
        style={{ borderRadius: '2rem', border: '8px solid #0f172a' }}
      >
        {/* Status bar */}
        <div className="flex items-center justify-between bg-surface-900 px-5 py-1.5">
          <span className="font-medium text-white" style={{ fontSize: '11px' }}>
            9:41
          </span>
          <span className="text-white/50" style={{ fontSize: '10px' }}>
            ● ● ●
          </span>
        </div>

        {/* WhatsApp-style header — #128C7E is WA's dark green, distinct from #25D366 */}
        <div className="flex items-center gap-2.5 bg-[#128C7E] px-3 py-2">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand">
            <Zap className="h-3.5 w-3.5 text-white" strokeWidth={2.5} />
          </div>
          <div>
            <p className="font-medium text-white" style={{ fontSize: '13px', lineHeight: 1.3 }}>
              Guardian
            </p>
            <p className="text-white/70" style={{ fontSize: '11px' }}>
              online
            </p>
          </div>
        </div>

        {/* Chat area */}
        <div
          className="flex flex-col gap-2 bg-[#e5ddd5] px-2 py-3"
          style={{ minHeight: '400px' }}
        >
          {CHAT_MESSAGES.map((msg, i) => (
            <ChatBubble key={i} {...msg} />
          ))}
        </div>
      </div>
    </div>
  )
}

function ChatBubble({ type, text, time }) {
  const isCustomer = type === 'customer'
  return (
    <div className={`flex ${isCustomer ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`max-w-[85%] px-3 py-2 ${
          isCustomer
            ? 'rounded-lg rounded-tr-none bg-[#dcf8c6]'
            : 'rounded-lg rounded-tl-none bg-white'
        }`}
        style={{ boxShadow: '0 1px 1px rgba(0,0,0,0.08)' }}
      >
        <p
          className="whitespace-pre-line text-surface-800"
          style={{ fontSize: '12px', lineHeight: '1.5' }}
        >
          {text}
        </p>
        <p
          className="mt-0.5 text-right text-surface-400"
          style={{ fontSize: '10px' }}
        >
          {time}
        </p>
      </div>
    </div>
  )
}

function SimulatorCapabilities() {
  const items = [
    {
      number: '01',
      title: 'Estoque em tempo real',
      body: 'Verifica disponibilidade antes de confirmar qualquer pedido.',
    },
    {
      number: '02',
      title: 'Agenda automática',
      body: 'Consulta horários livres e reserva sem precisar de um humano.',
    },
    {
      number: '03',
      title: 'PIX integrado',
      body: 'Gera o link de cobrança e confirma assim que o pagamento cai.',
    },
  ]

  return (
    <div className="flex max-w-xs flex-col gap-8">
      {items.map((item) => (
        <div key={item.number} className="flex items-start gap-4">
          {/* Large ordinal — surface-200 keeps it structural, not decorative green */}
          <span
            className="mt-0.5 shrink-0 font-semibold text-surface-200"
            style={{ fontSize: '1.5rem', lineHeight: 1 }}
          >
            {item.number}
          </span>
          <div>
            <p className="text-small font-semibold text-surface-900">{item.title}</p>
            <p className="mt-1 text-caption text-surface-500">{item.body}</p>
          </div>
        </div>
      ))}
    </div>
  )
}

// ─── Revenue Pillars ──────────────────────────────────────────────────────────

const PILLARS = [
  {
    Icon: ShoppingCart,
    title: 'Módulo de Vendas Autônomo',
    subtitle: 'Carrinho de compras e PIX integrados',
    body: 'Gerencia pedidos do início ao fim — consulta estoque, monta o carrinho, gera o link PIX e confirma o pagamento automaticamente.',
  },
  {
    Icon: CalendarDays,
    title: 'Agendamentos Inteligentes',
    subtitle: 'Consulta dinâmica de horários livres',
    body: 'Verifica a agenda em tempo real, reserva o horário no momento da conversa e envia confirmação automática ao cliente.',
  },
  {
    Icon: Truck,
    title: 'Logística Inteligente',
    subtitle: 'Cálculo de frete automatizado via CEP',
    body: 'Integra com sua tabela de fretes, calcula o custo pela localização do cliente e inclui no pedido sem intervenção manual.',
  },
]

function PillarsSection() {
  return (
    <section className="border-b border-surface-100 bg-surface-0">
      <div className="mx-auto max-w-5xl px-6 py-20 md:py-24">
        <div className="mb-12 text-center">
          <p className="mb-3 text-caption font-medium uppercase tracking-widest text-surface-400">
            Funcionalidades
          </p>
          <h2
            className="text-heading font-semibold text-surface-900"
            style={{ letterSpacing: '-0.015em' }}
          >
            Tudo que seu negócio precisa
          </h2>
          <p className="mx-auto mt-3 max-w-md text-small text-surface-500">
            Três módulos independentes, funcionando juntos em uma única atendente virtual.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
          {PILLARS.map((pillar) => (
            <PillarCard key={pillar.title} {...pillar} />
          ))}
        </div>
      </div>
    </section>
  )
}

function PillarCard({ Icon, title, subtitle, body }) {
  return (
    <div className="rounded-xl border border-surface-100 bg-white p-6">
      {/* Icon container — surface-50 bg keeps it neutral per Precision Rule */}
      <div className="mb-5 flex h-10 w-10 items-center justify-center rounded-lg border border-surface-100 bg-surface-50">
        <Icon className="h-5 w-5 text-surface-500" strokeWidth={1.5} />
      </div>
      <p className="text-small font-semibold text-surface-900">{title}</p>
      <p className="mt-1 text-caption font-medium text-surface-400">{subtitle}</p>
      <p className="mt-3 text-caption leading-relaxed text-surface-500">{body}</p>
    </div>
  )
}

// ─── Final CTA ────────────────────────────────────────────────────────────────

function FinalCtaSection({ user, loading, onCta }) {
  return (
    <section className="bg-white">
      <div className="mx-auto max-w-2xl px-6 py-20 text-center md:py-24">
        <h2
          className="text-heading font-semibold text-surface-900"
          style={{ letterSpacing: '-0.015em' }}
        >
          Pronto para automatizar seu atendimento?
        </h2>
        <p className="mx-auto mt-4 max-w-md text-small text-surface-500">
          Configure seu assistente em 2 minutos e deixe a IA cuidar dos pedidos, agendamentos e cobranças enquanto você foca no que importa.
        </p>
        <Button size="lg" onClick={onCta} disabled={loading} className="mt-8 gap-2 px-8">
          {user ? 'Ir para o painel' : 'Criar meu assistente grátis'}
          <ChevronRight className="h-4 w-4" />
        </Button>
        <p className="mt-3 text-caption text-surface-400">Sem cartão de crédito</p>
      </div>
    </section>
  )
}

// ─── Footer ───────────────────────────────────────────────────────────────────

function SiteFooter() {
  return (
    <footer className="border-t border-surface-100 bg-surface-0">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-6">
        <div className="flex items-center gap-2">
          <div className="flex h-6 w-6 items-center justify-center rounded bg-brand">
            <Zap className="h-3 w-3 text-white" strokeWidth={2.5} />
          </div>
          <span className="text-caption font-semibold text-surface-900">Guardian</span>
        </div>
        <p className="text-caption text-surface-400">
          © {new Date().getFullYear()} Guardian. Todos os direitos reservados.
        </p>
      </div>
    </footer>
  )
}
