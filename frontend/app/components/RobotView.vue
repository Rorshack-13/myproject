<template>
  <NStack gap="xs">
    <svg viewBox="0 0 400 400" class="arena">
      <rect width="400" height="400" fill="#fafafa" stroke="#ddd" />
      <polyline :points="trail.join(' ')" fill="none" stroke="#90caf9" stroke-width="2" />
      <g :transform="`translate(${px} ${py}) rotate(${state.heading})`">
        <polygon points="0,-14 10,10 -10,10" fill="#1976d2" />
      </g>
    </svg>

    <NAlert v-if="!connected" color="red" title="Нет соединения с сервером…" />
    <NAlert v-else-if="!enabled" color="orange" title="Симуляция отключена" />
    <NGroup v-else gap="xs">
      <NBadge variant="light">Курс: {{ state.heading.toFixed(0) }}°</NBadge>
      <NBadge variant="light">X: {{ state.x.toFixed(2) }} м</NBadge>
      <NBadge variant="light">Y: {{ state.y.toFixed(2) }} м</NBadge>
      <NBadge :color="state.busy ? 'blue' : 'green'">
        {{ state.busy ? 'выполняет: ' + state.busy : 'свободен' }}
      </NBadge>
    </NGroup>
  </NStack>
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

const { connected, start } = useSocket<RobotMessage>('/robot/stream', onMessage)

onMounted(start)
</script>

<style scoped>
.arena { width: 100%; max-width: 700px; display: block; }
</style>