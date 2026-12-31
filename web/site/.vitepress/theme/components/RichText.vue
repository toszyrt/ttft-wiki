<script setup lang="ts">
import type { TextSegment } from '../data'
import EntryLink from './EntryLink.vue'

defineProps<{ segments?: TextSegment[]; fallback?: string }>()
</script>

<template>
  <template v-if="segments && segments.length">
    <template v-for="(seg, idx) in segments" :key="idx">
      <EntryLink v-if="seg.t === 'link' && seg.id" :id="seg.id">{{ seg.v }}</EntryLink>
      <template v-else>{{ seg.v }}</template>
    </template>
  </template>
  <template v-else>{{ fallback || '' }}</template>
</template>
