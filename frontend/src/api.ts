let csrfToken = ''

export async function ensureCsrf(): Promise<string> {
  const response = await fetch('/api/auth/csrf', { credentials: 'include' })
  const data = await response.json().catch(() => ({}))
  if (!response.ok || typeof data.csrf_token !== 'string') {
    throw new Error(data.error || 'Could not initialize secure session')
  }
  csrfToken = data.csrf_token
  return csrfToken
}

export async function api<T = unknown>(
  url: string,
  options: RequestInit = {}
): Promise<T> {
  const method = (options.method || 'GET').toUpperCase()
  const headers = new Headers(options.headers)

  if (method !== 'GET' && method !== 'HEAD' && method !== 'OPTIONS') {
    headers.set('X-CSRF-Token', await ensureCsrf())
  }

  const response = await fetch(url, {
    credentials: 'include',
    ...options,
    headers
  })
  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(
      typeof data.error === 'string'
        ? data.error
        : typeof data.message === 'string'
          ? data.message
          : `Request failed (${response.status})`
    )
  }

  return data as T
}
