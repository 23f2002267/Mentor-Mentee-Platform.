<script setup>
import { ref } from 'vue'

const model = defineModel({ type: String, default: '' })
defineProps({ invalid: Boolean })

const boxes = ref([])

function setDigits(digits, focusIndex) {
  model.value = digits.join('').slice(0, 6)
  boxes.value[Math.min(focusIndex, 5)]?.focus()
}

// Each box keeps its own position (a space while empty), so clearing one box doesn't shift the others.
function onInput(index, event) {
  const typed = event.target.value.replace(/\D/g, '').slice(-1)
  const digits = model.value.padEnd(6, ' ').slice(0, 6).split('')
  digits[index] = typed || ' '
  event.target.value = typed
  model.value = digits.join('').trimEnd()
  if (typed) boxes.value[Math.min(index + 1, 5)]?.focus()
}

function onKeydown(index, event) {
  if (event.key === 'Backspace' && !event.target.value && index > 0) {
    boxes.value[index - 1]?.focus()
  }
}

function onPaste(event) {
  const pasted = event.clipboardData.getData('text').replace(/\D/g, '').slice(0, 6)
  if (!pasted) return
  event.preventDefault()
  setDigits(pasted.split(''), pasted.length)
}
</script>

<template>
  <div class="otp-row" role="group" aria-label="6-digit code">
    <input
      v-for="i in 6"
      :key="i"
      :ref="(el) => (boxes[i - 1] = el)"
      class="form-control"
      :class="{ 'is-invalid': invalid }"
      style="background-image: none"
      inputmode="numeric"
      autocomplete="one-time-code"
      maxlength="1"
      :aria-label="`Digit ${i}`"
      :value="model[i - 1]?.trim() ?? ''"
      @input="onInput(i - 1, $event)"
      @keydown="onKeydown(i - 1, $event)"
      @focus="$event.target.select()"
      @paste="onPaste"
    />
  </div>
</template>
