import { defineStore } from 'pinia'
import { ref } from 'vue'

export type ToastType = 'success' | 'error' | 'warning' | 'info'

export interface Toast {
  id: number
  message: string
  type: ToastType
  duration: number
}

let toastId = 0

export const useUIStore = defineStore('ui', () => {
  const isSearchPopupVisible = ref<boolean>(false)
  const isLongExpanded = ref<boolean>(true)
  const isShortExpanded = ref<boolean>(true)
  const toasts = ref<Toast[]>([])

  function showSearchPopup() {
    isSearchPopupVisible.value = true
  }

  function hideSearchPopup() {
    isSearchPopupVisible.value = false
  }

  function toggleSearchPopup() {
    isSearchPopupVisible.value = !isSearchPopupVisible.value
  }

  function toggleLongExpanded() {
    isLongExpanded.value = !isLongExpanded.value
  }

  function toggleShortExpanded() {
    isShortExpanded.value = !isShortExpanded.value
  }

  function showToast(message: string, type: ToastType = 'info', duration: number = 2000) {
    const id = ++toastId
    const toast: Toast = { id, message, type, duration }
    toasts.value.push(toast)

    setTimeout(() => {
      removeToast(id)
    }, duration)

    return id
  }

  function removeToast(id: number) {
    const index = toasts.value.findIndex(t => t.id === id)
    if (index !== -1) {
      toasts.value.splice(index, 1)
    }
  }

  return {
    isSearchPopupVisible,
    isLongExpanded,
    isShortExpanded,
    toasts,
    showSearchPopup,
    hideSearchPopup,
    toggleSearchPopup,
    toggleLongExpanded,
    toggleShortExpanded,
    showToast,
    removeToast
  }
})