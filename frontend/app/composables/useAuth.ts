interface AuthUser {
  id: string
  roles: string[]
}

export const useAuth = () => {
  const user = useState<AuthUser | null>('auth:user', () => null)
  const api = import.meta.server ? useRequestFetch() : $fetch

  async function fetchMe() {
    try {
      user.value = await api<AuthUser>('/api/auth/me')
    } catch {
      user.value = null
    }
  }

  async function login(email: string, password: string) {
    await $fetch('/api/auth/login', { method: 'POST', body: { email, password } })
    await fetchMe()
  }

  async function logout() {
    await $fetch('/api/auth/logout', { method: 'POST' })
    user.value = null
  }

  return { user, fetchMe, login, logout }
}