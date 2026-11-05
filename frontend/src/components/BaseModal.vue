<script>
// Shared across instances so nested modals (details -> reject) stack correctly.
const openModals = []
</script>

<script setup>
import { onBeforeUnmount, onMounted, ref, useId } from 'vue'

const props = defineProps({
  title: { type: String, default: '' },
  size: { type: String, default: '' }, // Bootstrap modal size, e.g. "lg"
})
const emit = defineEmits(['close'])

const dialog = ref(null)
const titleId = useId()
const token = Symbol('modal')
const level = openModals.length

function onKeydown(event) {
  if (event.key === 'Escape' && openModals.at(-1) === token) emit('close')
}

onMounted(() => {
  openModals.push(token)
  document.addEventListener('keydown', onKeydown)
  document.body.style.overflow = 'hidden'
  dialog.value?.focus()
})

onBeforeUnmount(() => {
  openModals.splice(openModals.indexOf(token), 1)
  document.removeEventListener('keydown', onKeydown)
  if (!openModals.length) document.body.style.overflow = ''
})
</script>

<template>
  <Teleport to="body">
    <div class="modal-backdrop show" :style="{ zIndex: 1050 + level * 10 }"></div>
    <div
      ref="dialog"
      class="modal d-block"
      :style="{ zIndex: 1055 + level * 10 }"
      tabindex="-1"
      role="dialog"
      aria-modal="true"
      :aria-labelledby="titleId"
      @mousedown.self="emit('close')"
    >
      <div class="modal-dialog modal-dialog-centered modal-dialog-scrollable" :class="size && `modal-${size}`">
        <div class="modal-content">
          <div class="modal-header border-0 pb-1">
            <h2 :id="titleId" class="modal-title fs-5 fw-bold">{{ title }}</h2>
            <button type="button" class="btn-close" aria-label="Close" @click="emit('close')"></button>
          </div>
          <div class="modal-body pt-2">
            <slot />
          </div>
          <div v-if="$slots.footer" class="modal-footer border-0 pt-0">
            <slot name="footer" />
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>
