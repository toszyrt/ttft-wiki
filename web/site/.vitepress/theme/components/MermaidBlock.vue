<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { useData } from 'vitepress'

const props = defineProps<{ code: string }>()
const { isDark } = useData()

const svg = ref('')
const err = ref('')
const uid = 'mmd-' + Math.random().toString(36).slice(2, 10)
let renderSeq = 0

async function renderDiagram() {
  if (typeof window === 'undefined') return
  const seq = ++renderSeq
  try {
    const mod = await import('mermaid')
    const mermaid = mod.default || mod
    mermaid.initialize({
      startOnLoad: false,
      securityLevel: 'strict',
      theme: 'base',
      themeVariables: isDark.value
        ? {
            background: 'transparent',
            primaryColor: '#162038',
            primaryTextColor: '#edf1f9',
            primaryBorderColor: '#4e6fa8',
            secondaryColor: '#121a2e',
            tertiaryColor: '#0e1526',
            lineColor: '#e0693c',
            edgeLabelBackground: '#10182b',
            clusterBkg: '#11192c',
            clusterBorder: '#354e80',
          }
        : {
            background: 'transparent',
            primaryColor: '#f4f3ee',
            primaryTextColor: '#0f182b',
            primaryBorderColor: '#29437a',
            secondaryColor: '#f8f7f3',
            tertiaryColor: '#faf9f5',
            lineColor: '#c94c24',
            edgeLabelBackground: '#fbfaf7',
            clusterBkg: '#f4f3ee',
            clusterBorder: '#b8c1d4',
          },
      fontFamily: '"PingFang SC", "Noto Sans SC", "Manrope", sans-serif',
      flowchart: { useMaxWidth: true, htmlLabels: true, curve: 'basis' },
    })
    const decoded = decodeURIComponent(props.code)
    const { svg: out } = await mermaid.render(`${uid}-${seq}`, decoded)
    if (seq === renderSeq) {
      svg.value = out
      err.value = ''
    }
  } catch (e: any) {
    if (seq === renderSeq) {
      err.value = e?.message || 'Mermaid 渲染失败'
    }
  }
}

onMounted(() => { renderDiagram() })
watch(isDark, () => { renderDiagram() })
onUnmounted(() => { renderSeq++ })
</script>

<template>
  <div class="iw-mermaid">
    <div v-if="svg" class="iw-mermaid-svg" v-html="svg" />
    <pre v-else class="iw-mermaid-fallback"><code>{{ decodeURIComponent(code) }}</code></pre>
    <p v-if="err" class="iw-mermaid-err">{{ err }}</p>
  </div>
</template>
