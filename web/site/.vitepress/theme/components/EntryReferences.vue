<script setup lang="ts">
import { computed } from 'vue'
import { getNode } from '../data'

const props = defineProps<{ id: string }>()
const sources = computed(() => getNode(props.id)?.sources || [])
</script>

<template>
  <section v-if="sources.length" class="iw-refs">
    <h2 id="references">参考资料</h2>
    <ol class="iw-refs-list">
      <li v-for="(s, idx) in sources" :key="s.url + idx">
        <span class="iw-ref-num iw-mono">[{{ idx + 1 }}]</span>
        <a :href="s.url" target="_blank" rel="noopener noreferrer" class="iw-ref-link">
          {{ s.label }} ↗
        </a>
      </li>
    </ol>
  </section>
</template>
