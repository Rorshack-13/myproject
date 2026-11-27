
<template>
  <NContainer size="lg" my="md">
    <NStack gap="md">
      <NGroup justify="space-between" align="center">
        <NTitle order="1">Мой проект</NTitle>
        <NGroup align="center" gap="xs">
          <NBadge v-for="r in user?.roles" :key="r" variant="light">{{ r }}</NBadge>
          <NButton variant="light" @click="onLogout">Выйти</NButton>
        </NGroup>
      </NGroup>

      <div class="grid">
        <NCard with-border>
          <NStack gap="xs">
            <strong>Backend</strong>
            <NBadge :color="status ? 'green' : 'red'">
              {{ status?.status ?? 'нет связи' }}
            </NBadge>
            <span v-if="status">{{ status.app }}</span>
          </NStack>
        </NCard>

        <NCard with-border>
          <NStack gap="xs">
            <strong>Симуляция</strong>
            <NSwitch
              :model-value="simulation"
              :label="simulation ? 'Включена' : 'Отключена'"
              :disabled="toggling || !connected"
              @update:model-value="toggleSimulation"
            />
          </NStack>
        </NCard>

        <NCard with-border>
          <NStack gap="xs">
            <strong>Ошибки</strong>
            <NGroup gap="xs">
              <NBadge color="red">ERR {{ count('err') }}</NBadge>
              <NBadge color="yellow">WARN {{ count('warn') }}</NBadge>
              <NBadge color="gray">INFO {{ count('info') }}</NBadge>
            </NGroup>
          </NStack>
        </NCard>

        <NCard with-border>
          <NStack gap="xs">
            <strong>Команды</strong>
            <span>Доступно: {{ commands?.length ?? 0 }}</span>
          </NStack>
        </NCard>
      </div>
    </NStack>
  </NContainer>
</template>

<script setup lang="ts">
definePageMeta({ roles: ['commands'] })

useHead({ title: 'Главная' })

interface Status { status: string; app: string }
interface Group { level: 'err' | 'warn' | 'info' }
interface ErrorsSnapshot { enabled: boolean; groups: Group[] }

const config = useRuntimeConfig()
const { user, logout } = useAuth()

const { data: status } = await useFetch<Status>('/api/')
const { data: commands } = await useAsyncData('home:commands', () =>
  apiFetch<unknown[]>('/api/commands'),
)

const simulation = ref(false)
const groups = ref<Group[]>([])
const toggling = ref(false)

const { status: wsStatus } = useWebSocket(`${config.public.wsBase}/errors/stream`, {
  autoReconnect: { retries: -1, delay: 1000 },
  onMessage(_, event) {
    try {
      const snap = JSON.parse(event.data) as ErrorsSnapshot
      simulation.value = snap.enabled
      groups.value = snap.groups
    } catch {
      /* пропускаем битое сообщение */
    }
  },
})

const connected = computed(() => wsStatus.value === 'OPEN')

async function toggleSimulation(value: boolean | undefined) {
  const enabled = Boolean(value)
  toggling.value = true
  try {
    // Состояние придёт по сокету: backend рассылает снимок после clear()
    await apiFetch(`/api/simulation/${enabled ? 'enable' : 'disable'}`, { method: 'POST' })
  } finally {
    toggling.value = false
  }
}

const count = (level: Group['level']) => groups.value.filter(g => g.level === level).length

async function onLogout() {
  await logout()
  await navigateTo('/login')
}
</script>

<style scoped>
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--spacing-md);
}
</style>
