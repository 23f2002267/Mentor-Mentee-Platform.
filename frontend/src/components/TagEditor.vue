<script setup>
import { computed, ref } from 'vue'
import { AllMentorTags } from '@/constants/enums'

const model = defineModel({ type: Array, required: true })
const adding = ref(false)
const remaining = computed(() => AllMentorTags.filter((t) => !model.value.includes(t)))

function add(event) {
  if (event.target.value) model.value = [...model.value, event.target.value]
  adding.value = false
}
function remove(tag) {
  model.value = model.value.filter((t) => t !== tag)
}
</script>

<template>
  <div class="d-flex flex-wrap align-items-center gap-2">
    <button v-for="tag in model" :key="tag" type="button" class="chip active" :aria-label="`Remove ${tag}`" @click="remove(tag)">
      {{ tag }} <i class="bi bi-x" aria-hidden="true"></i>
    </button>
    <select v-if="adding" class="form-select form-select-sm w-auto" aria-label="Add a topic" @change="add" @blur="adding = false">
      <option value="">Choose...</option>
      <option v-for="tag in remaining" :key="tag" :value="tag">{{ tag }}</option>
    </select>
    <button v-else-if="remaining.length" type="button" class="chip" @click="adding = true">+ Add</button>
  </div>
</template>
