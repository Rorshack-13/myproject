export default defineNuxtRouteMiddleware(async (to) => {
  const { user, fetchMe } = useAuth()

  if (!user.value) await fetchMe()

  if (to.path === '/login' && user.value) return navigateTo('/')

  if (to.meta.public) return

  if (!user.value) return navigateTo('/login')

  const roles = to.meta.roles as string[] | undefined
  if (roles && !roles.some(r => user.value!.roles.includes(r))) {
    return abortNavigation('Нет доступа')
  }
})