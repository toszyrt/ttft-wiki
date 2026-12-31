<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { getNode } from '../data'

const props = defineProps<{ id: string }>()
const plan = computed(() => getNode(props.id))
const bundle = computed(() => plan.value?.data?.bundle)
const activeFile = ref(0)
const copied = ref('')
const fileTexts = ref<Record<string, string>>({})
const loadingFiles = ref(false)

onMounted(async () => {
  const url = bundle.value?.filesUrl
  if (!url || typeof window === 'undefined') return
  loadingFiles.value = true
  try {
    const res = await fetch(url)
    if (res.ok) fileTexts.value = await res.json()
  } catch {} finally {
    loadingFiles.value = false
  }
})

function currentText(name: string): string {
  return fileTexts.value[name] ?? (loadingFiles.value ? '# 加载部署文件内容中...' : '# 离线文件预览不可用，请点击上方下载完整 ZIP 包')
}

async function copyText(key: string, text: string) {
  try {
    await navigator.clipboard.writeText(text)
    copied.value = key
    setTimeout(() => { if (copied.value === key) copied.value = '' }, 1800)
  } catch {}
}

function allFilesShell() {
  if (!bundle.value?.files?.length) return ''
  return bundle.value.files.map((f: any) => `cat <<'EOF' > ${f.name}\n${currentText(f.name)}\nEOF`).join('\n\n')
}
</script>

<template>
  <div v-if="!bundle" class="iw-muted-note">当前方案尚未打包独立部署包。</div>
  <div v-else>
    <div class="iw-bundle-bar">
      <div style="margin-right:auto;">
        <strong style="font-size:14.5px;display:block;">{{ bundle.title }}</strong>
        <small style="font-size:12px;color:var(--vp-c-text-3);">
          运行时：<code>{{ bundle.runtime?.kind || 'kubernetes' }}</code> / {{ bundle.files?.length || 0 }} 个部署文件 / {{ bundle.components?.length || 0 }} 个组件
        </small>
      </div>
      <a v-if="bundle.zipUrl" :href="bundle.zipUrl" download class="iw-btn-primary">下载完整 ZIP 包</a>
      <button type="button" class="iw-btn-ghost" @click="copyText('all', allFilesShell())">
        {{ copied === 'all' ? '已复制导出脚本 ✓' : '复制一键落盘脚本' }}
      </button>
    </div>

    <div v-if="bundle.runtime?.image" style="margin-bottom:14px;font-size:13.5px;">
      <strong>默认镜像：</strong><code>{{ bundle.runtime.image }}</code>
    </div>

    <div v-if="bundle.components?.length" style="margin-bottom:18px;">
      <h3>组件清单</h3>
      <table>
        <thead>
          <tr>
            <th style="text-align:left;">组件</th>
            <th style="text-align:left;">职责</th>
            <th style="text-align:left;">规模 / 节点</th>
            <th style="text-align:left;">对应文件</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="c in bundle.components" :key="c.id">
            <td><strong>{{ c.name }}</strong> <code style="font-size:11.5px;">{{ c.id }}</code></td>
            <td>{{ c.role }}</td>
            <td>{{ c.scale }}</td>
            <td><code>{{ c.file }}</code></td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="bundle.patches?.length" style="margin-bottom:18px;">
      <h3>补丁与镜像改造</h3>
      <ul>
        <li v-for="(pt, i) in bundle.patches" :key="i">
          <strong>{{ pt.name }}</strong>（阶段：<code>{{ pt.stage }}</code>）— {{ pt.target }}
          <div v-if="pt.verify" style="font-size:12.5px;color:var(--vp-c-text-2);margin-top:2px;">核验：{{ pt.verify }}</div>
        </li>
      </ul>
    </div>

    <div v-if="bundle.requires?.length" style="margin-bottom:18px;">
      <h3>前置环境要求</h3>
      <ul>
        <li v-for="(req, i) in bundle.requires" :key="i">{{ req }}</li>
      </ul>
    </div>

    <div v-if="bundle.steps?.length" style="margin-bottom:18px;">
      <h3>上线步骤</h3>
      <ol>
        <li v-for="(st, i) in bundle.steps" :key="i">{{ st }}</li>
      </ol>
    </div>

    <div v-if="bundle.files?.length">
      <h3>部署文件内容浏览</h3>
      <div class="iw-file-tabs">
        <button
          v-for="(f, idx) in bundle.files"
          :key="f.name"
          type="button"
          class="iw-file-tab"
          :class="{ active: activeFile === idx }"
          @click="activeFile = idx"
        >
          {{ f.name }}
        </button>
        <button
          type="button"
          class="iw-btn-ghost"
          style="margin-left:auto;"
          @click="copyText('file', currentText(bundle.files[activeFile].name))"
        >
          {{ copied === 'file' ? '已复制当前文件 ✓' : '复制当前文件' }}
        </button>
      </div>
      <div v-if="bundle.files[activeFile]" class="iw-file-preview">
        <div class="iw-file-preview-head">
          <span>{{ bundle.files[activeFile].label || bundle.files[activeFile].name }}</span>
          <code style="font-size:11px;">sha256: {{ (bundle.files[activeFile].sha256 || '').slice(0, 12) }}</code>
        </div>
        <pre class="iw-file-preview-code"><code>{{ currentText(bundle.files[activeFile].name) }}</code></pre>
      </div>
    </div>
  </div>
</template>
