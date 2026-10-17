<template>
  <div style="font-family: sans-serif; max-width: 320px; margin: 40px auto;">
    <h1>Вход</h1>
    <form @submit.prevent="submit">
      <input v-model="email" type="email" placeholder="Email" required /><br />
      <input v-model="password" type="password" placeholder="Пароль" required /><br />
      <button type="submit" :disabled="loading">Войти</button>
    </form>
    <p v-if="error" style="color: red">{{ error }}</p>
  </div>
</template>

<script setup lang="ts">
definePageMeta({ public: true })

const { login } = useAuth()
const email = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function submit() {
  error.value = ''
  loading.value = true
  try {
    await login(email.value, password.value)
    await navigateTo('/')
  } catch {
    error.value = 'Неверный email или пароль'
  } finally {
    loading.value = false
  }
}
</script>