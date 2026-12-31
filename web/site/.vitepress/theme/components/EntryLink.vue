<script setup lang="ts">
import { computed } from 'vue'
import { getNode, iconUrl } from '../data'

const props = defineProps<{ id: string; showIcon?: boolean }>()
const node = computed(() => getNode(props.id))
</script>

<template>
  <a
    v-if="node"
    :href="node.slug"
    class="iw-concept"
    :class="node.colorToken"
    :data-iw-entry="node.id"
    data-iw-tip="1"
  ><img
    v-if="showIcon && node.hasOwnIcon && node.icon"
    :src="iconUrl(node.icon)"
    class="iw-concept-icon"
    width="14"
    height="14"
    alt=""
    aria-hidden="true"
  /><slot>{{ node.shortTitle || node.title }}</slot></a>
  <span v-else><slot /></span>
</template>
