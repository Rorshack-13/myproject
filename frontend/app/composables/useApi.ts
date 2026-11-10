type FetchOptions = Parameters<typeof $fetch>[1]
type RefreshResult = 'ok' | 'denied' | 'error'

const AUTH_ERRORS = [401, 403]
const NO_REFRESH = ['/api/auth/login', '/api/auth/refresh', '/api/auth/logout']

let refreshing: Promise<RefreshResult> | null = null

function statusOf(e: unknown): number {
  const err = e as { response?: { status?: number }; statusCode?: number } | null
  return err?.response?.status ?? err?.statusCode ?? 0
}

async function doRefresh(): Promise<RefreshResult> {
  const request = async (): Promise<RefreshResult> => {
    try {
      await $fetch('/api/auth/refresh', { method: 'POST' })
      return 'ok'
    } catch (e) {
      return AUTH_ERRORS.includes(statusOf(e)) ? 'denied' : 'error'
    }
  }

  // Cookie общая для вкладок: без блокировки две вкладки шлют refresh одновременно,
  // и вторая получает отказ по уже ротированному токену.
  return 'locks' in navigator ? navigator.locks.request('auth-refresh', request) : request()
}

export function refreshSession(): Promise<RefreshResult> {
  refreshing ??= doRefresh().finally(() => {
    refreshing = null
  })
  return refreshing
}

export async function sessionExpired() {
  useState('auth:user').value = null
  await navigateTo('/login')
}

export async function apiFetch<T = unknown>(
  url: string,
  options?: FetchOptions,
  { redirect = true }: { redirect?: boolean } = {},
): Promise<T> {
  try {
    return await $fetch<T>(url, options)
  } catch (e) {
    if (!AUTH_ERRORS.includes(statusOf(e)) || NO_REFRESH.includes(url)) throw e

    const result = await refreshSession()

    if (result === 'error') throw e // сеть или сервер лежат: это не про авторизацию
    if (result === 'denied') {
      if (redirect) await sessionExpired()
      throw e
    }

    return await $fetch<T>(url, options) // один повтор
  }
}