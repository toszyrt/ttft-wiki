<script setup lang="ts">
import { computed } from 'vue'
import { getNode } from '../data'

const props = defineProps<{ id: string }>()
const tags = computed(() => getNode(props.id)?.categoryTags || [])
</script>

<template>
  <nav v-if="tags.length" class="iw-cats-bar" aria-label="词条分类">
    <a :href="$u('/categories/')" class="iw-cats-label">分类</a>
    <div class="iw-cats-list">
      <template v-for="(tag, idx) in tags" :key="tag.id">
        <span v-if="idx > 0" class="iw-cats-sep" aria-hidden="true">|</span>
        <a
          :href="tag.route"
          class="iw-cats-item"
          :class="{ 'is-cross': !tag.primary }"
          :title="tag.primary ? '主分类' : '交叉分类'"
        >
          {{ tag.label }}
          <em v-if="!tag.primary" class="iw-cats-cross">交叉</em>
        </a>
      </template>
    </div>
  </nav>
</template>
