import { useState } from 'react'
import { ArrowUpRight, Search } from 'lucide-react'
import { searchComplaints } from '../api/client'

function SemanticSearch() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [searched, setSearched] = useState(false)

  const runSearch = async (event) => {
    event.preventDefault()
    setLoading(true)
    setError('')
    setSearched(true)
    try {
      const data = await searchComplaints(query)
      setResults(data.results)
    } catch (requestError) {
      setError(requestError.message)
      setResults([])
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <div className="mb-4">
        <p className="text-xs font-bold uppercase tracking-[0.16em] text-violet-700">
          Cross-lingual
        </p>
        <h2 className="mt-1 text-lg font-semibold text-slate-950">Semantic ticket search</h2>
        <p className="mt-1 text-sm text-slate-500">
          Find similar reports across languages, not just matching words.
        </p>
      </div>
      <form onSubmit={runSearch} className="flex gap-2">
        <label className="relative min-w-0 flex-1">
          <span className="sr-only">Search complaints</span>
          <Search
            size={16}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
          />
          <input
            required
            maxLength={500}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Try a phrase in any language…"
            className="w-full rounded-lg border border-slate-200 bg-slate-50 py-2.5 pl-9 pr-3 text-sm outline-none focus:border-violet-400 focus:ring-2 focus:ring-violet-100"
          />
        </label>
        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg bg-violet-700 px-3.5 text-sm font-semibold text-white hover:bg-violet-800 disabled:opacity-60"
        >
          <Search size={15} />
          Search
        </button>
      </form>

      {error && (
        <p role="alert" className="mt-3 text-xs text-rose-700">
          Search failed: {error}
        </p>
      )}
      {loading && <p className="mt-4 text-xs text-slate-400">Searching the complaint index…</p>}
      {!loading && searched && !error && (
        <div className="mt-4 space-y-2">
          {results.length ? (
            results.map((item) => (
              <article
                key={item.id}
                className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2.5"
              >
                <div className="flex items-start justify-between gap-3">
                  <p className="line-clamp-2 text-xs leading-5 text-slate-700">{item.text}</p>
                  <span className="shrink-0 rounded-full bg-violet-100 px-2 py-1 text-[10px] font-bold tabular-nums text-violet-800">
                    {Math.round(item.search_similarity * 100)}%
                  </span>
                </div>
                <div className="mt-1 flex items-center gap-1 text-[10px] font-medium text-slate-400">
                  {item.ticket_code} · {item.ward} · {item.department}
                  <ArrowUpRight size={11} />
                </div>
              </article>
            ))
          ) : (
            <p className="rounded-lg bg-slate-50 px-3 py-4 text-center text-xs text-slate-500">
              No matching complaints found.
            </p>
          )}
        </div>
      )}
    </section>
  )
}

export default SemanticSearch
