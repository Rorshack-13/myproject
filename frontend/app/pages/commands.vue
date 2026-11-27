<template>
  <div class="wrap">
    <h1>Команды</h1>

    <div class="root">
      <RobotView />

      <NStack gap="xs" bg="var(--color-body)" p="sm" bdrs="sm">

        <p v-if="!commands?.length">Нет доступных команд</p>

        <div v-for="c in commands" :key="c.name" class="card">
          <div class="head">
            <strong>{{ c.title }}</strong>
            <span class="status" :class="runs[c.name]?.status">
              {{ statusLabels[runs[c.name]?.status ?? 'idle'] }}
            </span>
          </div>

          <NCard with-border v-for="p in c.params" :key="p.name" class="param">
            <label v-if="p.type === 'boolean'">
              <input v-model="fieldsOf(c.name)[p.name]" type="checkbox" /> {{ p.name }}
            </label>
            <label v-else>
              {{ p.name }}<span v-if="p.required">*</span>
              <input v-if="p.type === 'number'" v-model.number="fieldsOf(c.name)[p.name]" type="number" step="any" />
              <input v-else v-model="fieldsOf(c.name)[p.name]" type="text" maxlength="200" />
            </label>
          </NCard>

          <NButton :disabled="isActive(c.name)" @click="run(c)">
            Запустить
          </NButton>
          <span v-if="errors[c.name]" class="error">{{ errors[c.name] }}</span>

          <template v-for="r in runList(c.name)" :key="r.id">
            <p class="summary">{{ summary(r) }}</p>
            <progress :value="doneCount(r)" :max="r.steps.length" />
            <ul class="steps">
              <li v-for="(s, i) in r.steps" :key="i" :class="s.status">
                {{ stepLabels[s.status] }} Шаг {{ i + 1 }}: {{ s.name }}
              </li>
            </ul>
            <p v-if="r.error" class="error">{{ r.error }}</p>
          </template>
        </div>
      </NStack>
    </div>

  </div>
</template>

<script setup lang="ts">
definePageMeta({ roles: ['commands'] })

useHead({ title: 'Команды' })

interface Param { name: string; flag: string; type: 'string' | 'number' | 'boolean'; required: boolean }
interface Command { name: string; title: string; steps: string[]; params: Param[] }
interface Step { name: string; status: string }
interface Run { id: string; command: string; status: string; steps: Step[]; error: string | null }

const statusLabels: Record<string, string> = {
  idle: 'Не запускалась', pending: 'Ожидание', running: 'Выполняется',
  success: 'Успешно', failed: 'Ошибка',
}
const stepLabels: Record<string, string> = {
  pending: '○', running: '▶', success: '✓', failed: '✗', skipped: '–',
}

const { data: commands } = await useAsyncData('commands', () => apiFetch<Command[]>('/api/commands'))

const runs = reactive<Record<string, Run>>({})
const errors = reactive<Record<string, string>>({})
const values = reactive<Record<string, Record<string, any>>>({})

for (const c of commands.value ?? []) {
  const fields: Record<string, any> = {}
  for (const p of c.params) fields[p.name] = p.type === 'boolean' ? false : ''
  values[c.name] = fields
}

function fieldsOf(name: string): Record<string, any> {
  return (values[name] ??= {})
}

// Массив из 0 или 1 запуска: так в шаблоне не нужны проверки на undefined
function runList(name: string): Run[] {
  const r = runs[name]
  return r ? [r] : []
}

const isActive = (name: string) => ['pending', 'running'].includes(runs[name]?.status ?? '')
const doneCount = (r: Run) => r.steps.filter(s => s.status === 'success').length

function summary(r: Run): string {
  const total = r.steps.length
  const done = doneCount(r)
  const current = r.steps.findIndex(s => s.status === 'running')
  if (r.status === 'success') return `Готово: выполнено ${done} из ${total}`
  if (r.status === 'failed') return `Остановлено: выполнено ${done} из ${total}`
  if (current >= 0) return `Выполняется шаг ${current + 1} из ${total}. Выполнено: ${done}`
  return `Ожидание запуска. Шагов: ${total}`
}

async function run(c: Command) {
  errors[c.name] = ''
  const params: Record<string, any> = {}
  for (const p of c.params) {
    const v = fieldsOf(c.name)[p.name]
    if (v !== '' && v !== null && v !== undefined) params[p.name] = v
  }
  try {
    const started = await apiFetch<Run>(`/api/commands/${c.name}/run`, {
      method: 'POST',
      body: { params },
    })
    // Не затираем более свежее состояние, которое уже пришло по сокету
    if (runs[c.name]?.id !== started.id) runs[c.name] = started
  } catch (e: any) {
    errors[c.name] = e?.data?.detail ?? 'Не удалось запустить'
  }
}

const { start } = useSocket<Run>('/commands/status', (incoming) => {
  runs[incoming.command] = incoming
})

onMounted(start)
</script>

<style scoped>
.root {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--spacing-md);
}

.card {
  border: 1px solid #e3e3e3;
  border-radius: 10px;
  padding: 12px 16px;
  margin-bottom: 16px;
}

.head {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.param {
  margin: 6px 0;
}

.param input[type='text'],
.param input[type='number'] {
  margin-left: 8px;
}

.status.running {
  color: #1976d2;
}

.status.success {
  color: #2e7d32;
}

.status.failed {
  color: #d32f2f;
}

.summary {
  margin: 10px 0 4px;
  font-weight: 600;
}

progress {
  display: block;
  width: 100%;
  margin-top: 4px;
}

.steps {
  list-style: none;
  padding: 0;
  margin: 8px 0 0;
  font-family: monospace;
}

.steps .success {
  color: #2e7d32;
}

.steps .failed {
  color: #d32f2f;
}

.steps .running {
  color: #1976d2;
}

.steps .skipped,
.steps .pending {
  color: #888;
}

.error {
  color: #d32f2f;
  margin-left: 8px;
}
</style>