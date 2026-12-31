<script setup lang="ts">
import { inject, onMounted, ref } from 'vue'
import { useData } from 'vitepress'

const { isDark } = useData()
const mounted = ref(false)
const toggleAppearance = inject<() => void>('toggle-appearance', () => {
  isDark.value = !isDark.value
})

onMounted(() => {
  mounted.value = true
})
</script>

<template>
  <button
    type="button"
    class="iw-theme-btn"
    :title="mounted ? (isDark ? '切换到浅色模式' : '切换到深色模式') : '切换明暗主题'"
    :aria-label="mounted ? (isDark ? '切换到浅色模式' : '切换到深色模式') : '切换明暗主题'"
    @click="toggleAppearance()"
  >
    <svg v-if="mounted && isDark" class="iw-theme-icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
    </svg>
    <svg v-else class="iw-theme-icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z" />
    </svg>
  </button>
</template>
