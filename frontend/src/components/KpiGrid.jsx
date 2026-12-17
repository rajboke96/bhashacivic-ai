import { CheckCircle2, GitMerge, Layers3, Tickets } from 'lucide-react'

const cards = [
  {
    key: 'total',
    label: 'Total Tickets',
    value: (stats) => stats?.total,
    icon: Tickets,
    tint: 'bg-slate-100 text-slate-700',
  },
  {
    key: 'cross',
    label: 'Multi-Dept CC Flagged',
    value: (stats) => stats?.cc,
    icon: Layers3,
    tint: 'bg-amber-100 text-amber-700',
  },
  {
    key: 'duplicates',
    label: 'Linked Duplicates',
    value: (stats) => stats?.duplicates,
    icon: GitMerge,
    tint: 'bg-violet-100 text-violet-700',
  },
  {
    key: 'auto-routed',
    label: 'High-Confidence Auto-Routed',
    value: (stats) => {
      const autoRouted = Number(stats?.auto_routed) || 0
      const total = Number(stats?.total) || 0
      const percentage = total ? Math.round((autoRouted / total) * 100) : 0
      return `${autoRouted.toLocaleString()} (${percentage}%)`
    },
    subtitle: (stats) =>
      `${Number(stats?.approved || 0).toLocaleString()} manually approved · ${Number(
        stats?.needs_review || 0,
      ).toLocaleString()} needs review`,
    icon: CheckCircle2,
    tint: 'bg-emerald-100 text-emerald-700',
  },
]

function KpiGrid({ stats, loading }) {
  return (
    <section aria-label="Ticket summary" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      {cards.map(({ key, label, value, subtitle, icon: Icon, tint }) => {
        const metric = value(stats)
        const displayMetric =
          typeof metric === 'number' ? metric.toLocaleString() : metric

        return (
          <article
            key={key}
            className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5"
          >
            <div className="flex items-start justify-between gap-3">
              <p className="text-xs font-semibold leading-5 text-slate-500 sm:text-sm">
                {label}
              </p>
              <span
                className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${tint}`}
              >
                <Icon size={17} />
              </span>
            </div>
            <p className="mt-3 text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">
              {loading ? '—' : displayMetric}
            </p>
            {subtitle && (
              <p className="mt-1 text-[11px] leading-4 text-slate-500">
                {loading ? '—' : subtitle(stats)}
              </p>
            )}
          </article>
        )
      })}
    </section>
  )
}

export default KpiGrid
