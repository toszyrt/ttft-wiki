<script setup lang="ts">
import { computed } from 'vue'
import { getNode, graph } from '../data'

const props = defineProps<{ id: string; collapsed?: boolean }>()
const node = computed(() => getNode(props.id))
const items = computed(() => graph.history?.entries?.[props.id] || [])
</script>

<template>
  <details v-if="collapsed" class="iw-history-fold">
    <summary>
      <span>Git 变更记录</span>
      <small>
        {{ items.length ? `共 ${items.length} 次提交，最近 ${items[0].time.slice(0, 10)}` : '暂无提交记录' }}
      </small>
    </summary>
    <div class="iw-history-fold-body">
      <p v-if="!items.length" class="iw-muted-sub" style="margin:0;">
        该词条暂未记录 Git 变更历史；源文件位于 <code>{{ node?.meta?.sourcePath }}</code>。
      </p>
      <article v-for="(v, i) in items" :key="v.sha" class="iw-hist-item">
        <div class="iw-hist-head">
          <span class="iw-badge" :class="{ ok: i === items.length - 1 }">{{ i === items.length - 1 ? '初始' : '修订' }}</span>
          <span class="iw-pill-subtle">{{ v.sha.slice(0, 7) }}</span>
          <strong>{{ v.subject }}</strong>
          <time>{{ v.time.slice(0, 16).replace('T', ' ') }}</time>
        </div>
      </article>
    </div>
  </details>

  <div v-else>
    <p v-if="!items.length" class="iw-muted-sub">
      该词条暂未记录 Git 变更历史；源文件位于 <code>{{ node?.meta?.sourcePath }}</code>。
    </p>
    <div v-else style="display:grid;gap:12px;">
      <article v-for="(v, i) in items" :key="v.sha" class="iw-hist-item">
        <div class="iw-hist-head">
          <span class="iw-badge" :class="{ ok: i === items.length - 1 }">{{ i === items.length - 1 ? '初始' : '修订' }}</span>
          <span class="iw-pill-subtle">{{ v.sha.slice(0, 7) }}</span>
          <strong>{{ v.subject }}</strong>
          <time>{{ v.time.slice(0, 16).replace('T', ' ') }}</time>
        </div>
      </article>
    </div>
  </div>
</template>
