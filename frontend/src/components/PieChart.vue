<script setup>
import { computed, ref } from 'vue'

// Part-to-whole pie. The legend always shows each label, count and share, so identity never relies on colour alone.
const props = defineProps({
  caption: { type: String, required: true },
  slices: { type: Array, required: true }, // [{ label, value, color }]
  unit: { type: String, default: '' },
})

const CENTER = 50
const RADIUS = 48

const hovered = ref(null)
const total = computed(() => props.slices.reduce((sum, slice) => sum + slice.value, 0))
const percent = (value) => (total.value ? Math.round((value / total.value) * 100) : 0)

const point = (angle) => {
  const radians = ((angle - 90) * Math.PI) / 180
  return `${CENTER + RADIUS * Math.cos(radians)} ${CENTER + RADIUS * Math.sin(radians)}`
}

const arcs = computed(() => {
  let start = 0
  return props.slices
    .map((slice, index) => ({ ...slice, index }))
    .filter((slice) => slice.value > 0)
    .map((slice) => {
      const sweep = (slice.value / total.value) * 360
      const end = start + sweep
      const path = `M${CENTER} ${CENTER}L${point(start)}A${RADIUS} ${RADIUS} 0 ${sweep > 180 ? 1 : 0} 1 ${point(end)}Z`
      start = end
      return { ...slice, path, whole: sweep >= 360, midAngle: end - sweep / 2 }
    })
})

const summary = computed(() =>
  props.slices.map((slice) => `${slice.label}: ${slice.value} (${percent(slice.value)}%)`).join(', '),
)
const hoveredSlice = computed(() => (hovered.value === null ? null : props.slices[hovered.value]))

// Starts at the middle of the hovered slice and runs to the right, so it stays inside the panel.
const tooltipStyle = computed(() => {
  const arc = arcs.value.find((item) => item.index === hovered.value)
  if (!arc) return {}
  const radians = ((arc.midAngle - 90) * Math.PI) / 180
  const distance = arc.whole ? 0 : RADIUS * 0.55
  return {
    left: `${CENTER + distance * Math.cos(radians)}%`,
    top: `${CENTER + distance * Math.sin(radians)}%`,
  }
})
</script>

<template>
  <figure class="mb-0 pie-figure">
    <figcaption class="fw-semibold small mb-2">{{ caption }}</figcaption>
    <p v-if="!total" class="small text-secondary mb-0">No data yet.</p>
    <div v-else class="pie-layout">
      <div class="pie-wrap">
        <svg viewBox="0 0 100 100" class="d-block w-100" role="img" :aria-label="`${caption}. ${summary}`">
          <template v-for="arc in arcs" :key="arc.label">
            <circle
              v-if="arc.whole"
              :cx="CENTER"
              :cy="CENTER"
              :r="RADIUS"
              :fill="arc.color"
              @mouseenter="hovered = arc.index"
              @mouseleave="hovered = null"
            />
            <path
              v-else
              :d="arc.path"
              :fill="arc.color"
              stroke="#fff"
              stroke-width="1.5"
              stroke-linejoin="round"
              :opacity="hovered === null || hovered === arc.index ? 1 : 0.4"
              @mouseenter="hovered = arc.index"
              @mouseleave="hovered = null"
            />
          </template>
        </svg>
        <div v-if="hoveredSlice" class="chart-tooltip pie-tooltip" :style="tooltipStyle">
          <div class="fw-semibold">{{ hoveredSlice.label }}</div>
          <div>{{ hoveredSlice.value }} {{ unit }} ({{ percent(hoveredSlice.value) }}%)</div>
        </div>
      </div>
      <ul class="pie-legend">
        <li
          v-for="(slice, index) in slices"
          :key="slice.label"
          :class="{ dimmed: hovered !== null && hovered !== index }"
          @mouseenter="hovered = slice.value > 0 ? index : null"
          @mouseleave="hovered = null"
        >
          <span class="legend-swatch" :style="{ background: slice.color }"></span>
          <span class="pie-label">{{ slice.label }}</span>
          <span class="pie-value">{{ slice.value }}<span class="text-secondary fw-normal"> &middot; {{ percent(slice.value) }}%</span></span>
        </li>
      </ul>
    </div>
  </figure>
</template>

<style scoped>
svg { width: 100%; height: auto; display: block; flex: 1; }/* Allows SVG to grow within a flex container */
.pie-figure { display: flex; flex-direction: column; height: 100%; }
.pie-layout { flex: 1 1 auto; min-height: 0; display: flex; align-items: center; gap: 1rem; }
.pie-wrap { position: relative; flex: 0 0 clamp(110px, 44%, 240px); height: 100%; display: flex; align-items: center; }
.pie-wrap svg { max-height: 100%; }
.pie-tooltip { transform: translateY(-50%); }
.pie-legend { flex: 1 1 0; min-width: 0; list-style: none; padding: 0; margin: 0; font-size: 0.8rem; }
.pie-legend li { display: flex; align-items: center; gap: 0.1rem; padding: 0.15rem 0; transition: opacity 0.12s; }
.pie-legend li.dimmed { opacity: 0.5; }
.pie-legend .legend-swatch { flex-shrink: 0; }
.pie-label { flex: 1; min-width: 0; }
.pie-value { font-weight: 600; white-space: nowrap; }

@media (prefers-reduced-motion: reduce) {
  .pie-legend li { transition: none; }
}
</style>
