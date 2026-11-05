import { computed, onBeforeUnmount, ref } from 'vue'

/** Countdown for "Resend OTP in 00:30" style timers. */
export function useCountdown(seconds = 30) {
  const remaining = ref(0)
  let timer = null

  function stop() {
    clearInterval(timer)
    timer = null
  }

  function start() {
    stop()
    remaining.value = seconds
    timer = setInterval(() => {
      remaining.value -= 1
      if (remaining.value <= 0) stop()
    }, 1000)
  }

  onBeforeUnmount(stop)

  const label = computed(() => `00:${String(remaining.value).padStart(2, '0')}`)
  const running = computed(() => remaining.value > 0)

  return { start, label, running }
}
