<script setup lang="ts">
defineProps<{ size?: 'nav' | 'hero' }>()
</script>

<template>
  <span class="iw-logo" :class="size === 'hero' ? 'iw-logo--hero' : 'iw-logo--nav'" aria-label="TTFT.WIKI">
    <svg class="iw-logo-reticle" viewBox="0 0 24 24" width="20" height="20" fill="none" aria-hidden="true">
      <path d="M3 8V3h5M21 8V3h-5M3 16v5h5M21 16v5h-5" stroke="currentColor" stroke-width="1.9" stroke-linecap="square"/>
      <rect x="7.5" y="7.5" width="9" height="9" stroke="currentColor" stroke-width="1.4" opacity="0.55"/>
      <rect x="10.2" y="10.2" width="3.6" height="3.6" class="iw-logo-die"/>
    </svg>
    <span class="iw-logo-text">
      <span class="iw-logo-infer">TTFT</span><span class="iw-logo-wiki">.WIKI</span>
    </span>
  </span>
</template>
