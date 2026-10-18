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
      Статус backend:
      <strong>{{ status?.status ?? 'нет связи' }}</strong>
      ({{ status?.app }})
    </p>

    <h2>Задачи</h2>
    <ul>
      <li v-for="task in tasks" :key="task.id">
        {{ task.title }} — {{ task.done ? 'готово' : 'в работе' }}
      </li>
    </ul>

    <form @submit.prevent="addTask">
      <input v-model="newTitle" placeholder="Новая задача" />
      <button type="submit">Добавить</button>
    </form>
  </div>
</template>

<script setup lang="ts">
definePageMeta({ roles: ['commands'] })

interface Status {
  status: string
  app: string
}

interface Task {
  id: number
  title: string
  done: boolean
}

const { user, logout } = useAuth()

const { data: status } = await useFetch<Status>('/api/')
const { data: tasks, refresh } = await useFetch<Task[]>('/api/tasks')

const newTitle = ref('')

async function addTask() {
  if (!newTitle.value.trim()) return
  await $fetch('/api/tasks', {
    method: 'POST',
    body: { title: newTitle.value }
  })
  newTitle.value = ''
  await refresh()
}

async function onLogout() {
  await logout()
  await navigateTo('/login')
}
</script>