<template>
  <div class="page">
    <div class="theme">
      <NThemeToggle />
    </div>

    <NCard with-border class="card">
      <form @submit.prevent="submit">
        <NStack gap="md">
          <NStack gap="xs" align="center">
            <div class="logo">
              <Icon name="lucide:bot" size="32" />
            </div>
            <NTitle order="2">Мой проект</NTitle>
            <NText>Войдите, чтобы управлять роботом</NText>
          </NStack>

          <NEmailInput
            v-model="email"
            label="Email"
            placeholder="you@example.com"
            autocomplete="username"
            required
          />
          <NPasswordInput
            v-model="password"
            label="Пароль"
            placeholder="Ваш пароль"
            autocomplete="current-password"
            required
          />

          <NAlert
            v-if="error"
            color="red"
            icon="lucide:circle-alert"
            :title="error"
          />

          <NButton type="submit" class="submit" :loading="loading">
            Войти
          </NButton>
        </NStack>
      </form>
    </NCard>
  </div>
</template>

<script setup lang="ts">
definePageMeta({ public: true })
useHead({ title: 'Вход' })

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

<style scoped>
.page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--spacing-md);
}

.theme {
  position: fixed;
  top: var(--spacing-md);
  right: var(--spacing-md);
}

.card {
  width: 100%;
  max-width: 380px;
}

.logo {
  display: grid;
  place-items: center;
  width: 56px;
  height: 56px;
  border-radius: 16px;
  background: var(--color-primary-light, rgba(25, 118, 210, 0.12));
  color: var(--color-primary-filled, #1976d2);
}

.submit {
  width: 100%;
}
</style>