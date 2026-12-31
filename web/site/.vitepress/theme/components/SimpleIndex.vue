<script setup lang="ts">
import { computed } from 'vue'
import { entriesByType, iconUrl } from '../data'

const props = defineProps<{ type: 'dataset' | 'protocol' | 'harness' }>()
const items = computed(() => entriesByType(props.type))
</script>

<template>
  <div class="iw-card-list">
    <a v-for="item in items" :key="item.id" :href="item.slug" :data-iw-entry="item.id" class="iw-row-card" style="grid-template-columns:1fr auto;">
      <div class="iw-row-name">
        <div>
          <strong :class="item.colorToken">{{ item.title }}</strong>
          <small>{{ item.summary }}</small>
        </div>
      </div>
      <span class="iw-badge ok">{{ item.planCount }} 套方案引用</span>
    </a>
  </div>
</template>
