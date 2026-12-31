<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useData, useRoute, useRouter } from 'vitepress'
import DefaultTheme from 'vitepress/theme'
import { graph, nodes, siteHref, stripBase } from './data'
import BrandWordmark from './components/BrandWordmark.vue'
import InlineSearch from './components/InlineSearch.vue'
import EntryTooltip from './components/EntryTooltip.vue'
import ThemeToggle from './components/ThemeToggle.vue'
import WikiToc from './components/WikiToc.vue'

const { Layout } = DefaultTheme
const { frontmatter } = useData()
const route = useRoute()
const router = useRouter()

const isPageLayout = computed(() => frontmatter.value.layout === 'page' || frontmatter.value.layout === 'home')
const isWideDoc = computed(() => frontmatter.value.aside === false)
const showTopBtn = ref(false)

function checkRedirect(path: string) {
  const bare = stripBase(path)
  const norm = bare.endsWith('/') ? bare : bare + '/'
  const target = graph.redirects?.[norm] || graph.redirects?.[bare]
  if (target && siteHref(target) !== path) {
    router.go(siteHref(target))
  }
}

function goRandomEntry() {
  const pool = Object.values(nodes).filter(
    (n) => n.status === 'verified' && n.slug !== route.path && n.slug !== `${route.path}/`
  )
  if (!pool.length) return
  const pick = pool[Math.floor(Math.random() * pool.length)]
  router.go(pick.slug)
}

function scrollToTop() {
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function onScroll() {
  showTopBtn.value = window.scrollY > 240
}

onMounted(() => {
  checkRedirect(route.path)
  window.addEventListener('scroll', onScroll, { passive: true })
  onScroll()
})
onUnmounted(() => {
  window.removeEventListener('scroll', onScroll)
})
watch(() => route.path, (p) => checkRedirect(p))
</script>

<template>
  <div class="moe-shell" :class="{ 'is-wiki-doc': !isPageLayout, 'is-wide-doc': isWideDoc }">
    <Layout>
      <template #nav-bar-title-after>
        <BrandWordmark size="nav" />
      </template>

      <template #nav-bar-content-before>
        <InlineSearch />
      </template>

      <template #nav-bar-content-after>
        <button type="button" class="iw-nav-rand-btn" title="随机跳转一条词条" @click="goRandomEntry">随机词条</button>
        <ThemeToggle />
      </template>

      <template #nav-screen-content-after>
        <div class="iw-mobile-theme-row">
          <span>明暗主题</span>
          <ThemeToggle />
        </div>
      </template>

      <template #aside-top>
        <div class="moe-aside-rail">
          <div class="moe-rail-actions">
            <a :href="$u('/')" class="moe-rail-btn" title="返回首页" aria-label="返回首页">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>
            </a>
            <a :href="$u('/categories/')" class="moe-rail-btn" title="全站分类树" aria-label="全站分类树">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/></svg>
            </a>
            <button type="button" class="moe-rail-btn" title="随机逛一条词条" aria-label="随机词条" @click="goRandomEntry">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="8.5" cy="8.5" r="1.2" fill="currentColor"/><circle cx="15.5" cy="8.5" r="1.2" fill="currentColor"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/><circle cx="8.5" cy="15.5" r="1.2" fill="currentColor"/><circle cx="15.5" cy="15.5" r="1.2" fill="currentColor"/></svg>
            </button>
            <button v-show="showTopBtn" type="button" class="moe-rail-btn" title="回到顶部" aria-label="回到顶部" @click="scrollToTop">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m18 15-6-6-6 6"/></svg>
            </button>
          </div>
          <WikiToc />
        </div>
      </template>

      <template #layout-bottom>
        <EntryTooltip />
      </template>
    </Layout>
  </div>
</template>
