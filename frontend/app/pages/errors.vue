<template>
  <div class="wrap">

    <div class="card">
      <div class="head">
        <h1>Ошибки</h1>
        <span v-if="critical" class="badge-crit">{{ critical }} критич.</span>
      </div>

      <div class="toolbar">
        <NSegmentedControl
          :data="tabs"
          v-model="filter"
        />
        <input v-model="query" class="search" placeholder="Код, система, текст..." />
      </div>

      <table>
        <thead>
          <tr>
            <th>Код</th>
            <th class="sortable" title="Сортировать по уровню" @click="sortBy = 'level'">
              Уровень <span v-if="sortBy === 'level'">↓</span>
            </th>
            <th>Система</th>
            <th>Сообщение</th>
            <th>Последняя</th>
            <th class="sortable right" title="Сортировать по количеству" @click="toggleSort('count')">
              Кол-во <span v-if="sortBy === 'count'">↓ ✕</span>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="g in rows" :key="g.code">
            <td class="code">{{ g.code }}</td>
            <td><span class="level" :class="g.level">{{ levelLabels[g.level] }}</span></td>
            <td>{{ g.system }}</td>
            <td>{{ g.last_message }}</td>
            <td class="muted">{{ new Date(g.last_seen).toLocaleTimeString() }}</td>
            <td class="right count" :class="{ crit: g.level === 'err' }">{{ g.count }}</td>
          </tr>
          <tr v-if="!rows.length">
            <td colspan="6">
              <NAlert 
                title="Ничего не найдено"
                icon="lucide:triangle-alert"
                color="orange"
              />
              <NEmpty
              title="Нет данных"
              variant="soft"
               />
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { SegmentedControlItem } from 'nuance-ui/components'

definePageMeta({ roles: ['commands'] })

useHead({title: "Ошибки"})

type Level = 'err' | 'warn' | 'info'

interface Group {
  code: string
  level: Level
  system: string
  count: number
  last_seen: string
  last_message: string
}

interface State {
  enabled: boolean
  groups: Group[]
}

const levelLabels: Record<Level, string> = { err: 'ERR', warn: 'WARN', info: 'INFO' }

const { data: state } = useWebSocket<string>('ws://127.0.0.1:8000/errors/stream')

const filter = ref<'all' | Level>('all')
const sortBy = ref<'level' | 'count'>('level')
const query = ref('')

function toggleSort(key: 'level' | 'count') {
  sortBy.value = sortBy.value === key ? 'level' : key
}

const all = computed(() => {
  const value = state.value ?? "{}"
  return (JSON.parse(value) as State)?.groups || []
})
watchEffect(() => console.log(all.value))
const countOf = (l: Level) => all.value.filter(g => g.level === l).length
const critical = computed(() => countOf('err'))

const tabs = computed<SegmentedControlItem[]>(() => [
  { value: 'all', label: `Все ${all.value.length}` },
  { value: 'err', label: `Ошибки ${countOf('err')}` },
  { value: 'warn', label:  `Предупреждение ${countOf('warn')}` },
  { value: 'info', label: `Инфо ${countOf('info')}` },
])

const rows = computed(() => {
  const q = query.value.trim().toLowerCase()
  let list = all.value.filter(g => filter.value === 'all' || g.level === filter.value)
  if (q) {
    list = list.filter(g =>
      [g.code, g.system, g.last_message].some(s => s.toLowerCase().includes(q)),
    )
  }
  if (sortBy.value === 'count') list = [...list].sort((a, b) => b.count - a.count)
  return list
})

</script>

<style scoped>
.wrap { font-family: sans-serif; max-width: 1100px; margin: 24px auto; padding: 0 16px; }
.card { border: 1px solid #e3e3e3; border-radius: 10px; background: #fff; color: #222; overflow: hidden; }
.head { display: flex; align-items: center; gap: 12px; padding: 12px 16px; border-bottom: 1px solid #eee; }
.head h1 { font-size: 16px; margin: 0; }
.badge-crit { background: #fde8e8; color: #d32f2f; font-size: 12px; font-weight: 600; padding: 2px 8px; border-radius: 6px; }
.toolbar { display: flex; gap: 12px; padding: 12px 16px; }
.tabs { display: flex; background: #f3f3f3; border-radius: 8px; padding: 2px; }
.tabs button { border: 0; background: transparent; padding: 6px 12px; border-radius: 6px; cursor: pointer; font-size: 13px; }
.tabs button.active { background: #fff; box-shadow: 0 1px 2px rgba(0,0,0,.12); }
.num { color: #888; margin-left: 4px; }
.search { flex: 1; border: 1px solid #e3e3e3; border-radius: 8px; padding: 6px 12px; font-size: 13px; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th { text-align: left; font-size: 11px; color: #888; text-transform: uppercase; padding: 10px 16px; border-bottom: 1px solid #eee; }
td { padding: 12px 16px; border-bottom: 1px solid #f0f0f0; }
.sortable { cursor: pointer; }
.right { text-align: right; }
.code { font-family: monospace; font-weight: 700; }
.muted { color: #888; }
.count { font-family: monospace; font-weight: 700; }
.count.crit { color: #d32f2f; }
.level { font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 4px; }
.level.err { background: #fde8e8; color: #d32f2f; }
.level.warn { background: #fff3cd; color: #b58100; }
.level.info { background: #eceff1; color: #546e7a; }
.empty { text-align: center; color: #888; }
</style>