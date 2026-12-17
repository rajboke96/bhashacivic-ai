import { Activity, RefreshCw, Sparkles } from 'lucide-react'

function Header({ connected, syncing, onSync, onViewBenchmark }) {
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-10">
        <a href="/" className="flex items-center gap-3 no-underline">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-emerald-700 text-white shadow-sm shadow-emerald-900/15">
            <Activity size={21} strokeWidth={2.2} />
          </div>
          <div>
            <p className="text-base font-bold tracking-tight text-slate-950">BhashaCivic AI</p>
            <p className="mt-0.5 text-[11px] font-medium tracking-wide text-slate-400">
              CIVIC INTELLIGENCE
            </p>
          </div>
        </a>

        <div className="flex flex-wrap items-center gap-2 sm:gap-3">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-violet-200 bg-violet-50 px-2.5 py-1.5 text-[10px] font-semibold text-violet-700 sm:px-3 sm:text-xs">
            <Sparkles size={13} />
            Param 2 Embedding • 2048-d
          </span>
          <span
            className={`inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-semibold ${
              connected
                ? 'bg-emerald-50 text-emerald-700'
                : 'bg-slate-100 text-slate-500'
            }`}
            aria-live="polite"
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                connected ? 'bg-emerald-500' : 'bg-slate-400'
              }`}
            />
            {connected ? 'Backend connected' : 'Backend disconnected'}
          </span>
          <button
            type="button"
            onClick={onViewBenchmark}
            className="rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-semibold text-slate-700 transition hover:border-violet-300 hover:bg-violet-50 hover:text-violet-700"
          >
            View Benchmark
          </button>
          <button
            type="button"
            onClick={onSync}
            disabled={syncing}
            className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-3.5 py-2 text-sm font-semibold text-white transition hover:bg-slate-700 disabled:cursor-wait disabled:opacity-70"
          >
            <RefreshCw size={15} className={syncing ? 'animate-spin' : ''} />
            Sync
          </button>
        </div>
      </div>
    </header>
  )
}

export default Header
