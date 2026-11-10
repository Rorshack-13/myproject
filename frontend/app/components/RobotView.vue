<template>
  <div class="robot">
    <button type="button" @click="toggleAutoUpdate">
      {{ autoUpdate ? 'Выключить автообновление' : 'Включить автообновление' }}
    </button>
    <span>
      {{ autoUpdate ? 'Автообновление включено' : 'Автообновление выключено' }}
    </span>

    <svg viewBox="0 0 400 400" class="arena">
      <rect width="400" height="400" fill="#fafafa" stroke="#ddd" />
      <polyline :points="trail.join(' ')" fill="none" stroke="#90caf9" stroke-width="2" />
      <g :transform="`translate(${px} ${py}) rotate(${state.heading})`">
        <polygon points="0,-14 10,10 -10,10" fill="#1976d2" />
      </g>
    </svg>

    <p v-if="autoUpdate && !connected" class="off">Нет соединения с сервером…</p>
    <p v-else-if="autoUpdate && !enabled" class="off">Симуляция отключена</p>
    <p v-else>
      Курс: {{ state.heading.toFixed(0) }}° · X: {{ state.x.toFixed(2) }} м ·
      Y: {{ state.y.toFixed(2) }} м ·
      {{ state.busy ? 'выполняет: ' + state.busy : 'свободен' }}
    </p>
  </div>
</template>

<script setup lang="ts">
interface RobotMessage {
  x: number
  y: number
  heading: number
  busy: string | null
  enabled: boolean
}

const SCALE = 40 // пикселей на метр
const MAX_TRAIL = 2000

const state = reactive({ x: 0, y: 0, heading: 0, busy: null as string | null })
const enabled = ref(true)
const trail = ref<string[]>([])
const autoUpdate = ref(true)

const px = computed(() => 200 + state.x * SCALE)
const py = computed(() => 200 - state.y * SCALE)

function onMessage(msg: RobotMessage) {
  const { enabled: isEnabled, ...robot } = msg
  Object.assign(state, robot)
  enabled.value = isEnabled

  const point = `${px.value.toFixed(1)},${py.value.toFixed(1)}`
  if (trail.value[trail.value.length - 1] !== point) {
    trail.value.push(point)
    if (trail.value.length > MAX_TRAIL) trail.value.shift()
  }
}

const { connected, start, stop } = useSocket<RobotMessage>('/robot/stream', onMessage)

function toggleAutoUpdate() {
  autoUpdate.value = !autoUpdate.value
  if (autoUpdate.value) start()
  else stop()
}

onMounted(start)
</script>

<style scoped>
.arena { width: 100%; max-width: 400px; display: block; }
.off { color: #d32f2f; }
</style>