import { onBeforeUnmount, onMounted, ref } from 'vue'

/** The window's current height, for dashboards that show more on taller screens. */
export function useWindowHeight() {
  const height = ref(window.innerHeight)
  const update = () => {
    height.value = window.innerHeight
  }
  onMounted(() => window.addEventListener('resize', update))
  onBeforeUnmount(() => window.removeEventListener('resize', update))
  return height
}
