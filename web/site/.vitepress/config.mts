import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vitepress'

const here = path.dirname(fileURLToPath(import.meta.url))
const vpNavPath = path.resolve(here, '../.generated/vp_nav.json')
const vpNavData = fs.existsSync(vpNavPath)
  ? JSON.parse(fs.readFileSync(vpNavPath, 'utf-8'))
  : { nav: [{ text: '全站分类树', link: '/categories/' }], sidebar: false }

function mermaidFencePlugin(md: any) {
  const defaultFence = md.renderer.rules.fence?.bind(md.renderer.rules)
  md.renderer.rules.fence = (tokens: any[], idx: number, options: any, env: any, self: any) => {
    const token = tokens[idx]
    const info = (token.info || '').trim().toLowerCase()
    if (info === 'mermaid') {
      const encoded = encodeURIComponent(token.content.trim())
      return `<MermaidBlock code="${encoded}" />\n`
    }
    return defaultFence ? defaultFence(tokens, idx, options, env, self) : self.renderToken(tokens, idx, options)
  }
}

const base = process.env.VITEPRESS_BASE || '/'
const basePrefix = base.replace(/\/$/, '')
const withSiteBase = (p: string) => `${basePrefix}${p}`

export default defineConfig({
  base,
  srcDir: '.generated',
  lang: 'zh-CN',
  appearance: 'dark',
  title: 'TTFT.WIKI',
  titleTemplate: ':title | TTFT.WIKI',
  description: '大模型推理优化开源知识库 — Open-Source LLM Inference Engineering Wiki',
  cleanUrls: true,
  head: [
    ['link', { rel: 'icon', type: 'image/svg+xml', href: withSiteBase('/icons/brand.svg') }],
    ['style', {}, `:root{--iw-bg-light:url("${withSiteBase('/bg/litho-light.svg')}");--iw-bg-dark:url("${withSiteBase('/bg/litho-dark.svg')}");--iw-bg-fallback:url("${withSiteBase('/bg/wiki-bg.jpg')}");}`],
  ],
  markdown: {
    math: true,
    theme: { light: 'github-light', dark: 'github-dark' },
    config: (md) => {
      md.use(mermaidFencePlugin)
    },
  },
  themeConfig: {
    siteTitle: false,
    nav: vpNavData.nav || [],
    sidebar: false,
    outline: false,
    docFooter: {
      prev: false,
      next: false,
    },
    returnToTopLabel: '回到顶部',
    sidebarMenuLabel: '目录',
    darkModeSwitchLabel: '明暗主题',
    lightModeSwitchTitle: '切换到浅色模式',
    darkModeSwitchTitle: '切换到深色模式',
    footer: {
      message: '开源协作知识库 · 内容由 TTFT.WIKI Knowledge Graph Compiler 自动校验并构建',
      copyright: 'TTFT.WIKI — MIT (Code) / CC BY-SA 4.0 (Content)',
    },
  },
})
