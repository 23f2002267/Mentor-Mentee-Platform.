<script setup>
const page = defineModel({ type: Number, required: true })
defineProps({ pages: { type: Number, required: true } })
</script>

<template>
  <nav v-if="pages > 1" aria-label="Pages" class="d-flex justify-content-center mt-4">
    <ul class="pagination pagination-sm mb-0">
      <li class="page-item" :class="{ disabled: page === 1 }">
        <button type="button" class="page-link text-reset" aria-label="Previous page" @click="page -= 1">&lsaquo;</button>
      </li>
      <li v-for="n in pages" :key="n" class="page-item">
        <button
          type="button"
          class="page-link"
          :class="page === n ? 'text-white' : 'text-reset'"
          :style="page === n ? { background: 'var(--brand)', borderColor: 'var(--brand)' } : {}"
          :aria-current="page === n ? 'page' : undefined"
          @click="page = n"
        >
          {{ n }}
        </button>
      </li>
      <li class="page-item" :class="{ disabled: page === pages }">
        <button type="button" class="page-link text-reset" aria-label="Next page" @click="page += 1">&rsaquo;</button>
      </li>
    </ul>
  </nav>
</template>
