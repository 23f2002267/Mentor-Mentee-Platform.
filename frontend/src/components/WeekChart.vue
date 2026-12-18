<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

// Grouped weekly bars on one shared axis, with hover tooltips, a legend and a screen-reader table.
const props = defineProps({
  labels: { type: Array, required: true },
  series: { type: Array, required: true }, // [{ name, color, values }]
  caption: { type: String, required: true },
  height: { type: Number, default: 200 },
  fill: Boolean, // Take the height of the surrounding panel instead of a fixed height.
})

// Drawn at the container's real width, so text keeps the same size on any screen.
const W = ref(640)
const measuredHeight = ref(200)
const H = computed(() => (props.fill ? measuredHeight.value : props.height))
const wrap = ref(null)
let observer = null
onMounted(() => {
  observer = new ResizeObserver(([entry]) => {
    if (entry.contentRect.width > 0) W.value = Math.round(entry.contentRect.width)
    if (entry.contentRect.height > 0) measuredHeight.value = Math.round(entry.contentRect.height)
  })
  observer.observe(wrap.value)
})
onBeforeUnmount(() => observer?.disconnect())
const PAD = { top: 14, right: 8, bottom: 26, left: 28 }
const plotW = computed(() => W.value - PAD.left - PAD.right)
const plotH = computed(() => H.value - PAD.top - PAD.bottom)
const BAR_GAP = 2

const hovered = ref(null)

const maxValue = computed(() => Math.max(1, ...props.series.flatMap((s) => s.values)))
// Whole-number gridlines: integer ticks at most four steps apart.
const ticks = computed(() => {
  const step = Math.max(1, Math.ceil(maxValue.value / 4))
  const list = []
  for (let v = 0; v <= maxValue.value + step - 1; v += step) list.push(v)
  return list
})
const top = computed(() => ticks.value.at(-1))
const y = (value) => PAD.top + plotH.value - (value / top.value) * plotH.value
const bandW = computed(() => plotW.value / props.labels.length)
// On narrow screens label every other week, always keeping the latest.
const showLabel = (week) => bandW.value >= 48 || (props.labels.length - 1 - week) % 2 === 0

function barPath(weekIndex, seriesIndex, value) {
  const groupW = Math.min(bandW.value * 0.6, 22 * props.series.length)
  const barW = (groupW - BAR_GAP * (props.series.length - 1)) / props.series.length
  const x = PAD.left + bandW.value * weekIndex + (bandW.value - groupW) / 2 + seriesIndex * (barW + BAR_GAP)
  const yTop = y(value)
  const base = PAD.top + plotH.value
  const r = Math.min(4, barW / 2, base - yTop)
  return `M${x},${base}V${yTop + r}Q${x},${yTop} ${x + r},${yTop}H${x + barW - r}Q${x + barW},${yTop} ${x + barW},${yTop + r}V${base}Z`
}

const tooltipStyle = computed(() => {
  if (hovered.value === null) return {}
  const center = PAD.left + bandW.value * (hovered.value + 0.5)
  const highest = Math.max(...props.series.map((s) => s.values[hovered.value]))
  // Tall bars would push the tooltip out of the top of the chart, so it stops at the chart's edge.
  const tooltipHeight = 28 + 18 * props.series.length
  const halfWidth = 70
  return {
    left: `${Math.min(W.value - halfWidth, Math.max(halfWidth, center))}px`,
    top: `${Math.max(tooltipHeight, y(highest))}px`,
  }
})
</script>

<template>
  <figure class="mb-0" :class="{ 'chart-fill': fill }">
    <figcaption class="d-flex flex-wrap justify-content-between column-gap-3 small mb-1">
      <span class="fw-semibold">{{ caption }}</span>
      <span v-if="series.length > 1" class="text-secondary">
        <span v-for="s in series" :key="s.name" class="ms-2">
          <span class="legend-swatch" :style="{ background: s.color }"></span>{{ s.name }}
        </span>
      </span>
    </figcaption>
    <div ref="wrap" class="chart-wrap">
      <svg :viewBox="`0 0 ${W} ${H}`" class="w-100 d-block" role="img" :aria-label="caption">
        <g v-for="tick in ticks" :key="tick">
          <line :x1="PAD.left" :x2="W - PAD.right" :y1="y(tick)" :y2="y(tick)" stroke="#e6e6e6" />
          <text :x="PAD.left - 6" :y="y(tick) + 3.5" text-anchor="end" font-size="10.5" fill="#666">{{ tick }}</text>
        </g>
        <g v-for="(label, week) in labels" :key="label">
          <rect v-if="hovered === week" :x="PAD.left + bandW * week" :y="PAD.top" :width="bandW" :height="plotH" fill="#f2f2f2" />
          <template v-for="(s, i) in series" :key="s.name">
            <path v-if="s.values[week] > 0" :d="barPath(week, i, s.values[week])" :fill="s.color" />
          </template>
          <text v-if="showLabel(week)" :x="PAD.left + bandW * (week + 0.5)" :y="H - 8" text-anchor="middle" font-size="10.5" fill="#666">{{ label }}</text>
          <rect
            :x="PAD.left + bandW * week"
            :y="PAD.top"
            :width="bandW"
            :height="plotH"
            fill="transparent"
            @mouseenter="hovered = week"
            @mouseleave="hovered = null"
          />
        </g>
      </svg>
      <div v-if="hovered !== null" class="chart-tooltip" :style="tooltipStyle">
        <div class="fw-semibold">Week of {{ labels[hovered] }}</div>
        <div v-for="s in series" :key="s.name">{{ s.name }}: {{ s.values[hovered] }}</div>
      </div>
    </div>
    <!-- A table ignores a 1px height, so the wrapper does the clipping. -->
    <div class="visually-hidden">
      <table>
        <caption>{{ caption }}</caption>
        <thead>
          <tr><th>Week of</th><th v-for="s in series" :key="s.name">{{ s.name }}</th></tr>
        </thead>
        <tbody>
          <tr v-for="(label, week) in labels" :key="label">
            <td>{{ label }}</td><td v-for="s in series" :key="s.name">{{ s.values[week] }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </figure>
</template>

<style scoped>
svg { width: 100%; height: auto; display: block; flex: 1; }/* Allows SVG to grow within a flex container */
.chart-fill { display: flex; flex-direction: column; height: 100%; }
.chart-fill .chart-wrap { flex: 1 1 0; min-height: 200px; }
.chart-fill svg { position: absolute; inset: 0; height: 100%; }

@media (min-width: 768px) and (min-height: 620px) {
  .chart-fill .chart-wrap { min-height: 90px; }
}
</style>
