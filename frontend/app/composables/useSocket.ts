export function useSocket<T>(path: string, onMessage: (data: T) => void) {
  const config = useRuntimeConfig()
  const connected = ref(false)

  let socket: WebSocket | null = null
  let stopped = true
  let retry = 0
  let lastRefresh = 0
  let timer: ReturnType<typeof setTimeout> | undefined

  function open() {
    if (stopped || socket) return

    const ws = new WebSocket(`${config.public.wsBase}${path}`)
    socket = ws
    let opened = false

    ws.onopen = () => {
      opened = true
      retry = 0
      connected.value = true
    }

    ws.onmessage = (event) => {
      try {
        onMessage(JSON.parse(event.data) as T)
      } catch {
        /* пропускаем битое сообщение */
      }
    }

    ws.onclose = async () => {
      if (stopped || socket !== ws) return
      socket = null
      connected.value = false

      // Не открылся — вероятно, истёк access-токен. Не чаще раза в 30 секунд.
      if (!opened && Date.now() - lastRefresh > 30_000) {
        lastRefresh = Date.now()
        const result = await refreshSession()
        if (stopped) return
        if (result === 'denied') {
          await sessionExpired()
          return
        }
      }

      timer = setTimeout(open, Math.min(1000 * 2 ** retry++, 15_000))
    }
  }

  function start() {
    stopped = false
    retry = 0
    open()
  }

  function stop() {
    stopped = true
    clearTimeout(timer)
    const ws = socket
    socket = null
    connected.value = false
    ws?.close()
  }

  onBeforeUnmount(stop)

  return { connected, start, stop }
}