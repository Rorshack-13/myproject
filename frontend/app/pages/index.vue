<template>
  <div style="font-family: sans-serif; max-width: 480px; margin: 40px auto;">
    <h1>Мой проект</h1>

    <p>
      Роли: {{ user?.roles.join(', ') }}
      <button @click="onLogout">Выйти</button>
    </p>

    <p>
    <NuxtLink to="/commands">Команды</NuxtLink>
    </p>

    <p>
    <NuxtLink to="/errors">Ошибки роботов</NuxtLink>
    </p>

    <p>
      Статус backend:
      <strong>{{ status?.status ?? 'нет связи' }}</strong>
      ({{ status?.app }})
    </p>

  </div>
</template>

<script setup lang="ts">
definePageMeta({ roles: ['commands'] })

interface Status {
  status: string
  app: string
}

const { user, logout } = useAuth()

const { data: status } = await useFetch<Status>('/api/')

async function onLogout() {
  await logout()
  await navigateTo('/login')
}
</script>