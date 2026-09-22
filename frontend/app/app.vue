<template>
  <div style="font-family: sans-serif; max-width: 480px; margin: 40px auto;">
    <h1>Мой проект</h1>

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
interface Status {
  status: string
  app: string
}

interface Task {
  id: number
  title: string
  done: boolean
}

const config = useRuntimeConfig()

const { data: status } = await useFetch<Status>(`${config.public.apiBase}/`)
const { data: tasks, refresh } = await useFetch<Task[]>(`${config.public.apiBase}/tasks`)

const newTitle = ref('')

async function addTask() {
  if (!newTitle.value.trim()) return
  await $fetch(`${config.public.apiBase}/tasks`, {
    method: 'POST',
    body: { title: newTitle.value }
  })
  newTitle.value = ''
  await refresh()
}
</script>