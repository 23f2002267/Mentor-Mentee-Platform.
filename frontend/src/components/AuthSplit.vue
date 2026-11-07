<script setup>
// Split-screen frame shared by the login and registration pages.
defineProps({
  title: { type: String, required: true },
  items: { type: Array, required: true }, // [{ icon, text }]
  formWidth: { type: Number, default: 440 },
})
</script>

<template>
  <div class="auth-split">
    <aside class="auth-aside maroon-dots">
      <div class="auth-aside-content">
        <p class="aside-eyebrow">IITM BS mentoring</p>
        <h2 class="aside-title">{{ title }}</h2>
        <ul class="aside-list">
          <li v-for="item in items" :key="item.text">
            <i class="bi" :class="item.icon" aria-hidden="true"></i>{{ item.text }}
          </li>
        </ul>
        <p class="aside-note">For students and alumni of the IITM BS Degree in Data Science and Applications</p>
      </div>
    </aside>

    <div class="auth-main">
      <div class="auth-form-wrap" :style="{ maxWidth: `${formWidth}px` }">
        <slot />
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth-split { display: grid; grid-template-columns: minmax(320px, 5fr) 7fr; min-height: calc(100vh - 61px); }

.auth-aside { position: relative; overflow: clip; padding: 3.5rem; color: #fff; }
.auth-aside::before { content: ''; position: absolute; left: -110px; bottom: -130px; width: 420px; height: 420px; border-radius: 50%; background: rgba(163, 29, 51, 0.75); }
/* Stays in view while a long form scrolls beside it. The panel uses overflow: clip because hidden would break this. */
.auth-aside-content { position: sticky; top: calc(61px + 3.5rem); }
.aside-eyebrow { color: #ffb3b3; font-weight: 700; font-size: 0.85rem; margin-bottom: 0.75rem; }
.aside-title { font-size: clamp(1.7rem, 2.6vw, 2.35rem); line-height: 1.2; margin-bottom: 1.75rem; color: #fff; text-wrap: balance; }
.aside-list { list-style: none; padding: 0; margin: 0 0 2rem; }
.aside-list li { display: flex; align-items: center; gap: 0.7rem; margin-bottom: 0.85rem; }
.aside-list i { display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; width: 2.1rem; height: 2.1rem; border-radius: 0.5rem; background: rgba(255, 255, 255, 0.14); }
.aside-note { margin: 0; font-size: 0.82rem; color: #f3dfe0; }

.auth-main { display: flex; justify-content: center; padding: 3rem 1.5rem; }
.auth-form-wrap { width: 100%; margin: auto 0; }

@media (max-width: 991.98px) {
  .auth-split { grid-template-columns: minmax(0, 1fr); min-height: 0; }
  .auth-aside { display: none; }
  .auth-main { padding: 2rem 1rem; }
}
</style>
