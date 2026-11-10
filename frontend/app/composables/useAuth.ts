interface AuthUser {
  id: string
  roles: string[]
}

export const useAuth = () => {
  const user = useState<AuthUser | null>('auth:user', () => null)

  async function fetchMe() {
    try {
      user.value = await apiFetch<AuthUser>('/api/auth/me', {}, { redirect: false })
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