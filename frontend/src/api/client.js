const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/+$/, '')

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}/api${path}`, {
    ...options,
    headers: {
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...options.headers,
    },
  })

  if (!response.ok) {
    let detail = `Request failed (${response.status})`
    try {
      const payload = await response.json()
      detail = payload.detail || detail
    } catch {
      // Keep the HTTP status message when the response is not JSON.
    }
    throw new Error(detail)
  }

  return response.json()
}

export const getHealth = () => request('/health')
export const getMeta = () => request('/meta')
export const getBenchmark = () => request('/benchmark')

export function getComplaints({
  page = 1,
  limit = 10,
  department = 'ALL',
  reviewFilter,
  ticketQuery,
} = {}) {
  const params = new URLSearchParams({
    page: String(page),
    limit: String(limit),
    department,
  })
  if (reviewFilter && reviewFilter !== 'ALL') {
    params.set('review_filter', reviewFilter)
  }
  if (ticketQuery?.trim()) params.set('ticket_query', ticketQuery.trim())
  return request(`/complaints?${params}`)
}

export const createComplaint = (payload) =>
  request('/complaints', {
    method: 'POST',
    body: JSON.stringify(payload),
  })

export const reviewComplaint = (complaintId, status, department, cc_department) =>
  request(`/complaints/${complaintId}`, {
    method: 'PATCH',
    body: JSON.stringify({ status, department, cc_department }),
  })

export const searchComplaints = (query, topK = 8) =>
  request('/search', {
    method: 'POST',
    body: JSON.stringify({ query, top_k: topK }),
  })
