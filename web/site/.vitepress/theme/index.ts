import type { Theme } from 'vitepress'
import DefaultTheme from 'vitepress/theme'
import Layout from './Layout.vue'
import { siteHref } from './data'
import './tokens.css'
import './wiki-codex.css'
import './celadon-theme.css'

// Core "Everything is an Entry" primitives
import EntryLink from './components/EntryLink.vue'
import RichText from './components/RichText.vue'
import EntryInfobox from './components/EntryInfobox.vue'
import EntryBacklinks from './components/EntryBacklinks.vue'
import EntryRelations from './components/EntryRelations.vue'
import EntryNavbox from './components/EntryNavbox.vue'
import EntryReferences from './components/EntryReferences.vue'
import EntryCategories from './components/EntryCategories.vue'
import BrandWordmark from './components/BrandWordmark.vue'
import CategoryAtlas from './components/CategoryAtlas.vue'
import CodexTable from './components/CodexTable.vue'
import CategoryPage from './components/CategoryPage.vue'
import CategoryTreeIndex from './components/CategoryTreeIndex.vue'
import ArticleHeader from './components/ArticleHeader.vue'

// Interactive view plugins
import PortalHome from './components/PortalHome.vue'
import GraphExplorer from './components/GraphExplorer.vue'
import ModelVisualizer from './components/ModelVisualizer.vue'
import MermaidBlock from './components/MermaidBlock.vue'
import RoiSimBar from './components/RoiSimBar.vue'
import PlansIndex from './components/PlansIndex.vue'
import ParetoChart from './components/ParetoChart.vue'
import PlanTopology from './components/PlanTopology.vue'
import PlanWorkbench from './components/PlanWorkbench.vue'
import PlanEconomics from './components/PlanEconomics.vue'
import PlanBundle from './components/PlanBundle.vue'
import RelatedPlans from './components/RelatedPlans.vue'
import RateTable from './components/RateTable.vue'
import ProvidersIndex from './components/ProvidersIndex.vue'
import PricingIndex from './components/PricingIndex.vue'
import ScenarioDetail from './components/ScenarioDetail.vue'
import WikiGuidesIndex from './components/WikiGuidesIndex.vue'
import SimpleIndex from './components/SimpleIndex.vue'
import RouterBench from './components/RouterBench.vue'
import GitHistory from './components/GitHistory.vue'

export default {
  extends: DefaultTheme,
  Layout,
  enhanceApp({ app }) {
    app.config.globalProperties.$u = siteHref
    const comps: Record<string, any> = {
      EntryLink, RichText, EntryInfobox, EntryRelations, EntryBacklinks, EntryNavbox, EntryReferences, EntryCategories, BrandWordmark,
      CategoryAtlas, CodexTable, CategoryPage, CategoryTreeIndex, ArticleHeader,
      PortalHome, GraphExplorer, ModelVisualizer, MermaidBlock, RoiSimBar,
      PlansIndex, ParetoChart, PlanTopology, PlanWorkbench, PlanEconomics, PlanBundle, RelatedPlans,
      RateTable, ProvidersIndex, PricingIndex, ScenarioDetail,
      WikiGuidesIndex, SimpleIndex, RouterBench, GitHistory,
    }
    for (const [name, comp] of Object.entries(comps)) {
      app.component(name, comp)
    }
  },
} satisfies Theme
