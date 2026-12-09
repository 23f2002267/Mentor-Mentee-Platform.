<script setup>
import { computed, nextTick, onBeforeUnmount, ref, useId } from 'vue'

// A dropdown of checkboxes. Selected values show as chips under it, each with a remove button.
const model = defineModel({ type: Array, required: true })
const props = defineProps({
  label: { type: String, required: true },
  options: { type: Array, required: true },
  placeholder: { type: String, default: 'Select one or more' },
  invalid: Boolean,
})

const id = useId()
const open = ref(false)
const root = ref(null)
const menu = ref(null)

const summary = computed(() => {
  if (!model.value.length) return props.placeholder
  if (model.value.length === 1) return model.value[0]
  return `${model.value.length} selected`
})

function toggle(option) {
  model.value = model.value.includes(option) ? model.value.filter((v) => v !== option) : [...model.value, option]
}
function remove(option) {
  model.value = model.value.filter((v) => v !== option)
}

function onOutside(event) {
  if (root.value && !root.value.contains(event.target)) close()
}
async function show() {
  open.value = true
  document.addEventListener('mousedown', onOutside)
  await nextTick()
  menu.value?.querySelector('input')?.focus()
}
function close() {
  open.value = false
  document.removeEventListener('mousedown', onOutside)
}
function onKeydown(event) {
  if (event.key === 'Escape' && open.value) {
    event.stopPropagation()
    close()
    root.value?.querySelector('button')?.focus()
  }
}
onBeforeUnmount(close)
</script>

<template>
  <div ref="root" class="multi-select" @keydown="onKeydown">
    <label :id="`${id}-label`" class="form-label" :for="`${id}-toggle`">{{ label }}</label>
    <button
      :id="`${id}-toggle`"
      type="button"
      class="form-select text-start"
      :class="{ 'is-invalid': invalid, 'text-secondary': !model.length }"
      aria-haspopup="true"
      :aria-expanded="open"
      :aria-controls="`${id}-menu`"
      @click="open ? close() : show()"
    >
      {{ summary }}
    </button>
    <div v-show="open" :id="`${id}-menu`" ref="menu" class="multi-select-menu" role="group" :aria-labelledby="`${id}-label`">
      <label v-for="option in options" :key="option" class="multi-select-option">
        <input type="checkbox" class="form-check-input mt-0" :checked="model.includes(option)" @change="toggle(option)" />
        <span>{{ option }}</span>
      </label>
    </div>
    <div v-if="model.length" class="d-flex flex-wrap gap-2 mt-2">
      <button v-for="option in model" :key="option" type="button" class="chip active" :aria-label="`Remove ${option} from ${label}`" @click="remove(option)">
        {{ option }} <i class="bi bi-x" aria-hidden="true"></i>
      </button>
    </div>
  </div>
</template>

<style scoped>
.multi-select { position: relative; }
.multi-select .form-select { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.multi-select-menu {
  position: absolute;
  z-index: 20;
  left: 0;
  right: 0;
  margin-top: 0.25rem;
  padding: 0.35rem 0;
  max-height: 16rem;
  overflow-y: auto;
  background: #fff;
  border: 1px solid var(--line);
  border-radius: 0.5rem;
  box-shadow: 0 0.5rem 1.25rem rgba(0, 0, 0, 0.12);
}
.multi-select-option { display: flex; align-items: center; gap: 0.6rem; padding: 0.45rem 0.85rem; margin: 0; cursor: pointer; }
.multi-select-option:hover { background: var(--surface-muted); }
</style>
