```vue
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
    <p v-if="offline" class="off">Робот недоступен (симулятор запущен?)</p>
    <p v-else>
      Курс: {{ state.heading.toFixed(0) }}° · X: {{ state.x.toFixed(2) }} м ·
      Y: {{ state.y.toFixed(2) }} м ·
      {{ state.busy ? 'выполняет: ' + state.busy : 'свободен' }}
    </p>
  </div>
</template>

<script setup lang="ts">
const SCALE = 40 // пикселей на метр

const state = reactive({ x: 0, y: 0, heading: 0, busy: null as string | null })
const offline = ref(false)
const trail = ref<string[]>([])
const autoUpdate = ref(true)

const px = computed(() => 200 + state.x * SCALE)
const py = computed(() => 200 - state.y * SCALE)

let timer: ReturnType<typeof setInterval> | undefined
let requestInProgress = false

async function poll() {
  if (!autoUpdate.value || requestInProgress) return

  requestInProgress = true

  try {
    const result = await $fetch('/api/robot/state')

    // Если обновление выключили во время запроса,
    // не обновляем состояние интерфейса.
    if (!autoUpdate.value) return

    Object.assign(state, result)
    offline.value = false

    const point = `${px.value.toFixed(1)},${py.value.toFixed(1)}`
    if (trail.value[trail.value.length - 1] !== point) {
      trail.value = [...trail.value.slice(-500), point]
    }
  } catch {
    if (autoUpdate.value) {
      offline.value = true
    }
  } finally {
    requestInProgress = false
  }
}

function toggleAutoUpdate() {
  autoUpdate.value = !autoUpdate.value

  if (!autoUpdate.value) {
    if (timer !== undefined) {
      clearInterval(timer)
      timer = undefined
    }

    return
  }

  void poll()
  timer = setInterval(() => void poll(), 1000)
}

onMounted(() => {
  void poll()
  timer = setInterval(() => void poll(), 1000)
})

onBeforeUnmount(() => {
  if (timer !== undefined) {
    clearInterval(timer)
  }
})
</script>

<style scoped>
.arena { width: 100%; max-width: 400px; display: block; }
.off { color: #d32f2f; }
</style>
```