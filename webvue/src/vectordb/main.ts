import { createApp } from 'vue'
import { createPinia } from 'pinia'
import VectorDBPage from './VectorDBPage.vue'

const app = createApp(VectorDBPage)
const pinia = createPinia()

app.use(pinia)
app.mount('#app')
