import { useEffect, useState } from 'react'
import { Activity, Check, X } from 'lucide-react'
import { getBenchmark } from '../api/client'

const metricRows = [
  {
    label: 'Top-1 Routing Accuracy',
    param: (data) => data.routing?.top1_accuracy_pct,
    baseline: (data) => data.routing?.keyword_accuracy_pct,
    suffix: '%',
  },
  {
    label: 'Multi-Dept CC Hit Rate',
    param: (data) => data.routing?.multi_dept_hit_rate_pct,
    baseline: () => null,
    suffix: '%',
  },
  {
    label: 'Cross-Lingual Deduplication Precision',
    param: (data) => data.deduplication?.precision_pct,
    baseline: () => null,
    suffix: '%',
  },
  {
    label: 'Cross-Lingual Deduplication Recall',
    param: (data) => data.deduplication?.recall_pct,
    baseline: () => null,
    suffix: '%',
  },
  {
    label: 'Cross-Lingual Retrieval Recall@1',
    param: (data) => data.retrieval?.recall_at_1_pct,
    baseline: () => 0,
    suffix: '%',
  },
]

function formatMetric(value, suffix) {
  return typeof value === 'number' ? `${value.toFixed(2)}${suffix}` : '—'
}

function BenchmarkModal({ open, onClose }) {
  const [result, setResult] = useState({ status: 'idle' })

  useEffect(() => {
    if (!open || result.status !== 'idle') return
    let cancelled = false
    getBenchmark()
      .then((data) => {
        if (!cancelled) setResult({ status: 'success', data })
      })
      .catch((requestError) => {
        if (!cancelled) setResult({ status: 'error', message: requestError.message })
      })
    return () => {
      cancelled = true
    }
  }, [open, result.status])

  if (!open) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/45 p-4 backdrop-blur-sm"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="benchmark-title"
        className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-2xl bg-white shadow-2xl"
      >
        <div className="flex items-start justify-between border-b border-slate-100 px-5 py-5 sm:px-7">
          <div>
            <div className="mb-2 inline-flex items-center gap-2 rounded-full bg-violet-50 px-2.5 py-1 text-xs font-semibold text-violet-700">
              <Activity size={13} />
              Evaluation snapshot
            </div>
            <h2 id="benchmark-title" className="text-xl font-semibold text-slate-950">
              Model benchmark
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Param 2 Embedding against the keyword baseline
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close benchmark"
            className="rounded-lg p-2 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X size={19} />
          </button>
        </div>

        <div className="p-5 sm:p-7">
          {result.status === 'idle' ? (
            <p className="py-12 text-center text-sm text-slate-500">Loading benchmark…</p>
          ) : result.status === 'error' ? (
            <div role="alert" className="rounded-xl bg-amber-50 p-4 text-sm text-amber-800">
              <p>Benchmark data is unavailable: {result.message}</p>
              <button
                type="button"
                onClick={() => setResult({ status: 'idle' })}
                className="mt-3 font-semibold text-amber-900 underline underline-offset-2"
              >
                Try again
              </button>
            </div>
          ) : result.status === 'success' ? (
            <>
              <div className="mb-4 grid grid-cols-[minmax(0,1fr)_112px_112px] gap-3 border-b border-slate-100 pb-3 text-xs font-bold uppercase tracking-wide text-slate-400 sm:grid-cols-[minmax(0,1fr)_150px_150px]">
                <span>Metric</span>
                <span className="text-right text-violet-700">Param 2</span>
                <span className="text-right">Keyword</span>
              </div>
              <div className="divide-y divide-slate-100">
                {metricRows.map((metric) => (
                  <div
                    key={metric.label}
                    className="grid grid-cols-[minmax(0,1fr)_112px_112px] items-center gap-3 py-4 text-sm sm:grid-cols-[minmax(0,1fr)_150px_150px]"
                  >
                    <span className="font-medium text-slate-700">{metric.label}</span>
                    <span className="text-right font-bold tabular-nums text-violet-700">
                      {formatMetric(metric.param(result.data), metric.suffix)}
                    </span>
                    <span className="text-right font-medium tabular-nums text-slate-500">
                      {formatMetric(metric.baseline(result.data), metric.suffix)}
                    </span>
                  </div>
                ))}
              </div>
              {result.data.routing?.total_samples && (
                <p className="mt-4 flex items-center gap-2 text-xs text-slate-400">
                  <Check size={14} className="text-emerald-600" />
                  Routing measured on {result.data.routing.total_samples} evaluation samples.
                  A dash means no keyword baseline is reported.
                </p>
              )}
            </>
          ) : null}
        </div>
      </section>
    </div>
  )
}

export default BenchmarkModal
