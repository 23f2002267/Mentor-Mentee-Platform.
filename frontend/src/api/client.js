// A small wrapper around fetch for the backend API (backend/README.md).
// Every error the backend sends has the shape { error: { code, message, details } }.

const configuredBaseUrl = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '')
const BASE_URL = import.meta.env.PROD && /devtunnels\.ms/i.test(configuredBaseUrl)
  ? '/api'
  : configuredBaseUrl
const PUBLISHABLE_KEY = import.meta.env.VITE_AMPLIFY_BACKEND_PUBLISHABLE_KEY
const TOKEN_KEY = 'mentoring.token'

export class ApiError extends Error {
  constructor(status, code, message, details = []) {
    super(message)
    this.status = status
    this.code = code
    this.details = details
  }

  /** The message for one field, when the backend rejected it. */
  fieldMessage(field) {
    return this.details.find((d) => d.field === field || d.field.endsWith(`.${field}`))?.message ?? ''
  }
}

// ---------- The login token ----------
// "Remember me" keeps the token across browser restarts; otherwise it lasts for this tab only.

function storages() {
  try {
    return [window.localStorage, window.sessionStorage]
  } catch {
    return []
  }
}

export function getToken() {
  for (const storage of storages()) {
    const token = storage.getItem(TOKEN_KEY)
    if (token) return token
  }
  return null
}

function tokenIsRemembered() {
  try {
    return Boolean(window.localStorage.getItem(TOKEN_KEY))
  } catch {
    return false
  }
}

export function setToken(token, remember = tokenIsRemembered()) {
  clearToken()
  const [local, session] = storages()
  try {
    ;(remember ? local : session)?.setItem(TOKEN_KEY, token)
  } catch {
    // Storage blocked: the login lasts until the page is closed.
  }
}

export function clearToken() {
  for (const storage of storages()) {
    try {
      storage.removeItem(TOKEN_KEY)
    } catch {
      // Ignore blocked storage.
    }
  }
}

// Set by the store, so an expired login sends the user back to the login page.
let onUnauthorized = () => {}
export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler
}

// ---------- Requests ----------

function queryString(query) {
  if (!query) return ''
  const params = new URLSearchParams()
  Object.entries(query).forEach(([key, value]) => {
    if (value === undefined || value === null || value === '') return
    ;(Array.isArray(value) ? value : [value]).forEach((item) => params.append(key, item))
  })
  const text = params.toString()
  return text ? `?${text}` : ''
}

export async function request(method, path, { body, query, auth = true } = {}) {
  const headers = { Accept: 'application/json' }
  if (PUBLISHABLE_KEY) headers.apikey = PUBLISHABLE_KEY
  const token = auth ? getToken() : null
  if (token) headers.Authorization = `Bearer ${token}`

  let payload
  if (body instanceof FormData) {
    payload = body
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }

  let response
  try {
    response = await fetch(`${BASE_URL}${path}${queryString(query)}`, { method, headers, body: payload })
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', "Can't reach the server. Check your connection and try again.")
  }

  if (response.status === 204) return null
  const data = await response.json().catch(() => null)

  if (!response.ok) {
    const error = data?.error
    const apiError = new ApiError(
      response.status,
      error?.code ?? 'HTTP_ERROR',
      error?.message ?? 'Something went wrong. Please try again.',
      error?.details ?? [],
    )
    // An expired or revoked login, on a request that needed one.
    if (response.status === 401 && token) onUnauthorized(apiError)
    throw apiError
  }
  return data
}

export const api = {
  get: (path, query) => request('GET', path, { query }),
  post: (path, body, options = {}) => request('POST', path, { body, ...options }),
  patch: (path, body) => request('PATCH', path, { body }),
  delete: (path) => request('DELETE', path),
}
