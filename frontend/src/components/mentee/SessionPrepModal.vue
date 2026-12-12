<script setup>
import { onMounted, ref } from 'vue'
import { aiApi } from '@/api/ai'
import BaseModal from '@/components/BaseModal.vue'
import { usePlatformStore } from '@/stores/platform'

const props = defineProps({ session: { type: Object, required: true } })
const emit = defineEmits(['close'])
const store = usePlatformStore()
const result = ref(null)
const busy = ref(true)

onMounted(async () => {
  try {
    result.value = await aiApi.sessionPrep(props.session.id)
  } catch (error) {
    store.toast(error.message, 'warning')
  } finally {
    busy.value = false
  }
})
</script>

<template>
  <BaseModal title="AI session prep" @close="emit('close')">
    <div v-if="busy" class="text-center py-4">
      <span class="spinner-border" aria-hidden="true"></span>
      <div class="small text-secondary mt-2">Preparing questions...</div>
    </div>
    <template v-else-if="result">
      <div class="panel mb-3">
        <div class="panel-title">Questions to ask</div>
        <ul class="mb-0"><li v-for="question in result.questions" :key="question">{{ question }}</li></ul>
      </div>
      <div class="panel">
        <div class="panel-title">Prep checklist</div>
        <ul class="mb-0"><li v-for="item in result.prep_checklist" :key="item">{{ item }}</li></ul>
      </div>
    </template>
    <p v-else class="text-secondary mb-0">The AI prep could not be generated.</p>
    <template #footer>
      <button type="button" class="btn btn-primary" @click="emit('close')">Close</button>
    </template>
  </BaseModal>
</template>
