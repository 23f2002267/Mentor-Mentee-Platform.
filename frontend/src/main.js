import { createApp } from 'vue'
import { createPinia } from 'pinia'

import '@fontsource/noto-sans/400.css'
import '@fontsource/noto-sans/500.css'
import '@fontsource/noto-sans/600.css'
import '@fontsource/noto-sans/700.css'
import 'bootstrap/dist/css/bootstrap.min.css'
import 'bootstrap-icons/font/bootstrap-icons.min.css'
import './assets/theme.css'

import App from './App.vue'
import router from './router'
import { connectAuthRedirect, usePlatformStore } from './stores/platform'

const savedTheme = localStorage.getItem('mentoring.theme')
document.documentElement.dataset.bsTheme = savedTheme === 'dark' || savedTheme === 'light'
  ? savedTheme
  : (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')

const app = createApp(App).use(createPinia()).use(router)
connectAuthRedirect(usePlatformStore(), router)
app.mount('#app')
