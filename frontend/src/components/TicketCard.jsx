import { useState } from 'react'
import {
  AlertTriangle,
  Check,
  GitMerge,
  MapPin,
  RotateCw,
  Ticket,
} from 'lucide-react'

function TicketCard({ ticket, departments, ccDepartments, saving, onReview }) {
  const [nextDepartment, setNextDepartment] = useState(ticket.department)
  const nextCcDepartment =
    ticket.cc_department === nextDepartment ? null : ticket.cc_department || null

  return (
    <article className="rounded-xl border border-slate-200 p-4 transition hover:border-slate-300 hover:shadow-sm">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 text-xs font-bold text-slate-900">
              <Ticket size={13} className="text-slate-400" />
              {ticket.ticket_code}
            </span>
            <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2 py-1 text-[10px] font-semibold text-slate-600">
              <MapPin size={11} />
              Ward {ticket.ward}
            </span>
          </div>
          <p className="mt-2 line-clamp-3 text-sm leading-5 text-slate-700">{ticket.text}</p>
        </div>
        <span className="shrink-0 rounded-full bg-slate-50 px-2 py-1 text-[10px] font-semibold text-slate-500">
          {ticket.status}
        </span>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-1.5">
        <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-[11px] font-semibold text-emerald-800">
          {ticket.department}
        </span>
        {ticket.cc_department && (
          <span className="rounded-full bg-amber-100 px-2.5 py-1 text-[11px] font-semibold text-amber-800">
            CC · {ticket.cc_department}
          </span>
        )}
        {ticket.duplicate_count > 1 && (
          <span className="inline-flex items-center gap-1 rounded-full bg-violet-100 px-2.5 py-1 text-[11px] font-semibold text-violet-800">
            <GitMerge size={12} />
            {ticket.duplicate_count - 1} linked duplicate
            {ticket.duplicate_count - 1 === 1 ? '' : 's'}
          </span>
        )}
        {ticket.needs_review && (
          <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2.5 py-1 text-[11px] font-semibold text-rose-800">
            <AlertTriangle size={12} />
            Needs review
          </span>
        )}
      </div>

      <div className="mt-3 flex flex-col justify-between gap-3 border-t border-slate-100 pt-3 sm:flex-row sm:items-center">
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-500">Routing confidence</span>
          <span className="text-xs font-bold tabular-nums text-slate-800">
            {Math.round(ticket.routing_confidence * 100)}%
          </span>
          <span className="h-1.5 w-16 overflow-hidden rounded-full bg-slate-100">
            <span
              className="block h-full rounded-full bg-emerald-500"
              style={{ width: `${Math.min(100, Math.max(0, ticket.routing_confidence * 100))}%` }}
            />
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="sr-only" htmlFor={`reassign-${ticket.id}`}>
            Reassign department
          </label>
          <select
            id={`reassign-${ticket.id}`}
            value={nextDepartment}
            onChange={(event) => setNextDepartment(event.target.value)}
            disabled={saving}
            className="max-w-40 rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs text-slate-700"
          >
            {departments.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
          <label className="sr-only" htmlFor={`cc-department-${ticket.id}`}>
            Cross-department assignment
          </label>
          <select
            id={`cc-department-${ticket.id}`}
            value={ticket.cc_department === ticket.department ? '' : ticket.cc_department || ''}
            onChange={(event) =>
              onReview(
                ticket.id,
                ticket.status,
                ticket.department,
                event.target.value || null,
              )
            }
            disabled={saving}
            className="max-w-40 rounded-lg border border-amber-200 bg-amber-50 px-2 py-1.5 text-xs text-amber-900"
          >
            <option value="">CC: None</option>
            {ccDepartments
              .filter((item) => item !== ticket.department)
              .map((item) => (
                <option key={item} value={item}>
                  CC: {item}
                </option>
              ))}
          </select>
          <button
            type="button"
            disabled={saving || nextDepartment === ticket.department}
            onClick={() =>
              onReview(ticket.id, ticket.status, nextDepartment, nextCcDepartment)
            }
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-40"
          >
            <RotateCw size={12} />
            Reassign
          </button>
          {ticket.needs_review && (
            <button
              type="button"
              disabled={saving}
              onClick={() =>
                onReview(ticket.id, 'APPROVED', nextDepartment, nextCcDepartment)
              }
              className="inline-flex items-center gap-1 rounded-lg bg-emerald-700 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-60"
            >
              <Check size={13} />
              Approve
            </button>
          )}
        </div>
      </div>
    </article>
  )
}

export default TicketCard
