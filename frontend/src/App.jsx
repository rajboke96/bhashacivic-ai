import { useCallback, useEffect, useState } from 'react'
import { Search } from 'lucide-react'
import {
  createComplaint,
  getComplaints,
  getHealth,
  getMeta,
  reviewComplaint,
} from './api/client'
import BenchmarkModal from './components/BenchmarkModal'
import ComplaintForm from './components/ComplaintForm'
import Header from './components/Header'
import KpiGrid from './components/KpiGrid'
import Pagination from './components/Pagination'
import SemanticSearch from './components/SemanticSearch'
import TicketCard from './components/TicketCard'

const PAGE_SIZE = 10

function fetchDashboardData(page, department, reviewFilter, ticketQuery) {
  return Promise.all([
    getHealth(),
    getMeta(),
    getComplaints({ page, limit: PAGE_SIZE, department, reviewFilter, ticketQuery }),
  ])
}

function App() {
  const [health, setHealth] = useState(null)
  const [meta, setMeta] = useState({ departments: [], wards: [] })
  const [complaintsData, setComplaintsData] = useState({
    complaints: [],
    total: 0,
    page: 1,
    limit: PAGE_SIZE,
    total_pages: 0,
    stats: {
      total: 0,
      cc: 0,
      duplicates: 0,
      auto_routed: 0,
      approved: 0,
      needs_review: 0,
    },
  })
  const [deptFilter, setDeptFilter] = useState('ALL')
  const [reviewFilter, setReviewFilter] = useState('ALL')
  const [ticketQuery, setTicketQuery] = useState('')
  const [page, setPage] = useState(1)
  const [refreshKey, setRefreshKey] = useState(0)
  const [loading, setLoading] = useState(true)
  const [syncing, setSyncing] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [benchmarkOpen, setBenchmarkOpen] = useState(false)
  const [savingTicketId, setSavingTicketId] = useState(null)

  const refreshDashboard = useCallback(() => {
    setSyncing(true)
    setLoading(true)
    setError('')
    setRefreshKey((current) => current + 1)
  }, [])

  useEffect(() => {
    let active = true
    fetchDashboardData(page, deptFilter, reviewFilter, ticketQuery)
      .then(([healthData, metaData, paginatedComplaints]) => {
        if (!active) return
        if (page > Math.max(1, paginatedComplaints.total_pages)) {
          setPage(Math.max(1, paginatedComplaints.total_pages))
          return
        }
        setHealth(healthData)
        setMeta(metaData)
        setComplaintsData(paginatedComplaints)
      })
      .catch((requestError) => {
        if (!active) return
        setHealth(null)
        setError(requestError.message)
      })
      .finally(() => {
        if (active) {
          setLoading(false)
          setSyncing(false)
        }
      })
    return () => {
      active = false
    }
  }, [page, deptFilter, reviewFilter, ticketQuery, refreshKey])

  const tickets = complaintsData.complaints

  const handleCreate = async (payload) => {
    const result = await createComplaint(payload)
    setNotice(
      result.action === 'MERGED_DUPLICATE'
        ? `Linked to ${result.complaint.ticket_code} as a duplicate.`
        : `Ticket ${result.complaint.ticket_code} routed to ${result.complaint.department}.`,
    )
    setPage(1)
    setLoading(true)
    setRefreshKey((current) => current + 1)
  }

  const handleReview = async (complaintId, status, department, ccDepartment) => {
    const ticket = tickets.find((item) => item.id === complaintId)
    if (!ticket) return

    setSavingTicketId(complaintId)
    setError('')
    try {
      const result = await reviewComplaint(
        complaintId,
        status,
        department,
        ccDepartment,
      )
      setComplaintsData((current) => ({
        ...current,
        complaints: current.complaints.map((item) =>
          item.id === complaintId ? result.complaint : item,
        ),
        stats: {
          ...current.stats,
          auto_routed:
            current.stats.auto_routed +
            Number(
              !result.complaint.needs_review &&
                result.complaint.status.toUpperCase() !== 'APPROVED',
            ) -
            Number(!ticket.needs_review && ticket.status.toUpperCase() !== 'APPROVED'),
          approved:
            current.stats.approved +
            Number(result.complaint.status.toUpperCase() === 'APPROVED') -
            Number(ticket.status.toUpperCase() === 'APPROVED'),
          needs_review:
            current.stats.needs_review +
            Number(result.complaint.needs_review) -
            Number(ticket.needs_review),
        },
      }))
      setNotice(
        status.toUpperCase() === 'APPROVED'
          ? `${ticket.ticket_code} approved.`
          : `${ticket.ticket_code} review updated.`,
      )
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setSavingTicketId(null)
    }
  }

  return (
    <div className="min-h-screen">
      <Header
        connected={Boolean(health)}
        syncing={syncing}
        onSync={refreshDashboard}
        onViewBenchmark={() => setBenchmarkOpen(true)}
      />

      <main className="mx-auto max-w-[1440px] px-4 pb-12 pt-8 sm:px-6 lg:px-10">
        <section className="mb-7 flex flex-col justify-between gap-5 md:flex-row md:items-end">
          <div>
            <p className="mb-2 text-xs font-bold uppercase tracking-[0.2em] text-emerald-700">
              Mumbai civic operations
            </p>
            <h1 className="text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl">
              Complaint command center
            </h1>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-500">
              Multilingual reports, intelligently routed and linked so every ward can act
              faster.
            </p>
          </div>
          <div className="flex items-center gap-2 self-start rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs text-slate-600 shadow-sm md:self-auto">
            <span className="relative flex h-2.5 w-2.5">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />
              <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-emerald-500" />
            </span>
            {health?.model || 'Param 2 routing active'}
          </div>
        </section>

        {error && (
          <div
            role="alert"
            className="mb-5 flex items-start justify-between gap-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
          >
            <span>Backend request failed: {error}</span>
            <button
              type="button"
              onClick={() => setError('')}
              className="font-semibold hover:text-rose-950"
            >
              Dismiss
            </button>
          </div>
        )}
        {notice && (
          <div
            role="status"
            className="mb-5 flex items-center justify-between gap-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800"
          >
            <span>{notice}</span>
            <button
              type="button"
              onClick={() => setNotice('')}
              className="font-semibold hover:text-emerald-950"
            >
              Dismiss
            </button>
          </div>
        )}

        <KpiGrid stats={complaintsData.stats} loading={loading} />

        <div className="mt-7 grid items-start gap-6 lg:grid-cols-[minmax(0,0.88fr)_minmax(0,1.12fr)]">
          <div className="space-y-6">
            <ComplaintForm wards={meta.wards} onSubmit={handleCreate} />
            <SemanticSearch />
          </div>

          <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
            <div className="mb-5 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.16em] text-slate-400">
                  Live queue
                </p>
                <h2 className="mt-1 text-xl font-semibold text-slate-900">
                  Officer Triage Queue
                </h2>
                <p className="mt-1 text-sm text-slate-500">
                  {complaintsData.total} ticket
                  {complaintsData.total === 1 ? '' : 's'} matched
                </p>
              </div>
              <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center">
                <label className="relative">
                  <span className="sr-only">Find ticket ID or code</span>
                  <Search
                    size={15}
                    className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                  />
                  <input
                    type="text"
                    maxLength={100}
                    value={ticketQuery}
                    onChange={(event) => {
                      setLoading(true)
                      setError('')
                      setPage(1)
                      setTicketQuery(event.target.value)
                    }}
                    placeholder="Find ID or BMC-..."
                    className="w-full rounded-lg border border-slate-200 bg-slate-50 py-2 pl-9 pr-9 text-sm text-slate-700 outline-none placeholder:text-slate-400 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100 sm:w-48"
                  />
                  {ticketQuery && (
                    <button
                      type="button"
                      aria-label="Clear ticket search"
                      onClick={() => {
                        setLoading(true)
                        setError('')
                        setPage(1)
                        setTicketQuery('')
                      }}
                      className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-slate-400 hover:bg-slate-200 hover:text-slate-700"
                    >
                      ×
                    </button>
                  )}
                </label>
                <label>
                  <span className="sr-only">Needs Review / Status</span>
                  <select
                    value={reviewFilter}
                    onChange={(event) => {
                      setLoading(true)
                      setError('')
                      setPage(1)
                      setReviewFilter(event.target.value)
                    }}
                    className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700 outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100 sm:w-auto"
                  >
                    <option value="ALL">All Statuses</option>
                    <option value="NEEDS_REVIEW">Needs Review</option>
                    <option value="PENDING">Pending Approval</option>
                    <option value="APPROVED">Approved</option>
                  </select>
                </label>
                <label>
                  <span className="sr-only">Department</span>
                  <select
                    value={deptFilter}
                    onChange={(event) => {
                      setLoading(true)
                      setError('')
                      setPage(1)
                      setDeptFilter(event.target.value)
                    }}
                    className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700 outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100 sm:w-auto"
                  >
                    <option value="ALL">All departments</option>
                    {meta.departments.map((item) => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            </div>

            {loading ? (
              <div className="rounded-xl border border-dashed border-slate-200 px-5 py-12 text-center text-sm text-slate-400">
                Loading the ward queue…
              </div>
            ) : tickets.length ? (
              <div className="space-y-3">
                {tickets.map((ticket) => (
                  <TicketCard
                    key={ticket.id}
                    ticket={ticket}
                    departments={meta.departments}
                    ccDepartments={meta.core_departments || meta.departments}
                    saving={savingTicketId === ticket.id}
                    onReview={handleReview}
                  />
                ))}
              </div>
            ) : (
              <div className="rounded-xl border border-dashed border-slate-200 px-5 py-12 text-center">
                <p className="text-sm font-medium text-slate-600">No complaints to show</p>
                <p className="mt-1 text-xs text-slate-400">
                  New reports will appear here after they are submitted.
                </p>
              </div>
            )}
            <Pagination
              page={page}
              limit={PAGE_SIZE}
              total={complaintsData.total}
              totalPages={complaintsData.total_pages}
              disabled={loading}
              onPageChange={(nextPage) => {
                setLoading(true)
                setPage(nextPage)
              }}
            />
          </section>
        </div>
      </main>

      <BenchmarkModal open={benchmarkOpen} onClose={() => setBenchmarkOpen(false)} />
    </div>
  )
}

export default App
