import { onBeforeUnmount, onMounted, ref } from 'vue'

const DESKTOP_MIN_WIDTH = 992
const DEFAULT_HEIGHT = 780

/**
 * The height a dashboard has to fill. Below desktop width the page scrolls normally,
 * so a tall phone or tablet shouldn't stretch charts or lengthen lists.
 */
export function useFitHeight() {
  const measure = () => (window.innerWidth >= DESKTOP_MIN_WIDTH ? window.innerHeight : DEFAULT_HEIGHT)
  const height = ref(measure())
  const update = () => {
    height.value = measure()
  }
  onMounted(() => window.addEventListener('resize', update))
  onBeforeUnmount(() => window.removeEventListener('resize', update))
  return height
}
