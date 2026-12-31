/** Pure ROI economics & currency formatting helpers (framework-agnostic for unit testing). */

export type CurrencyCode = 'CNY' | 'USD'

export interface EconomicsInput {
  rate: {
    input: number
    cached: number
    output: number
    offpeak?: number | null
  }
  run: {
    input_tps: number
    output_tps: number
    cache_hit_rate?: number | null
  }
  rentMonth: number
  nodes: number
  gpusPerNode: number
  hwGpuCount: number
  fullNode?: boolean
  scenario: {
    days: number
    discount: number
    gpuDiscount: number
    utilization: number
    cacheOverride: boolean
    cache: number
    peak: number
  }
}

export interface EconomicsResult {
  rent: number
  baseRent: number
  sales: number
  net: number
  weight: number
  inputPrice: number
  effectiveCache: number
  beforeDiscount: number
  minDiscount: number
  minLoad: number
}

export function fmtNumber(n: number | string, d = 2): string {
  return Number(n).toLocaleString('zh-CN', { maximumFractionDigits: d })
}

export function formatMoney(cnyAmount: number, currency: CurrencyCode = 'CNY', usdRate = 7.2): string {
  const rate = currency === 'USD' && usdRate > 0 ? usdRate : 1
  const val = cnyAmount / rate
  const abs = Math.abs(val)
  const decimals = currency === 'CNY' && Number.isInteger(val) ? 0 : (abs >= 1000 ? 0 : 2)
  const text = abs.toLocaleString('zh-CN', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
  const sym = currency === 'USD' ? '$' : '¥'
  return (val < -0.005 ? '−' : '') + sym + text
}

export function formatTokenRate(cnyPerMillion: number, currency: CurrencyCode = 'CNY', usdRate = 7.2): string {
  const rate = currency === 'USD' && usdRate > 0 ? usdRate : 1
  const val = cnyPerMillion / rate
  const sym = currency === 'USD' ? '$' : '¥'
  return `${sym}${fmtNumber(val, 2)}`
}

export function computeEconomics(input: EconomicsInput): EconomicsResult {
  const { rate, run, rentMonth, nodes, gpusPerNode, hwGpuCount, fullNode = false, scenario: sc } = input
  const share = fullNode ? 1 : gpusPerNode / hwGpuCount
  const baseRent = rentMonth * nodes * share
  const rent = baseRent * (sc.gpuDiscount / 10)
  const peak = sc.peak / 100
  const effectiveCache = sc.cacheOverride ? sc.cache : (run.cache_hit_rate ?? sc.cache)
  const hit = effectiveCache / 100
  const weight = rate.offpeak == null ? 1 : peak + (1 - peak) * rate.offpeak
  const inputPrice = (1 - hit) * rate.input + hit * rate.cached
  const perSecond = (run.input_tps * inputPrice + run.output_tps * rate.output) / 1e6
  const monthly = perSecond * sc.days * 86400 * weight
  const beforeDiscount = monthly * sc.utilization / 100
  const atFullLoad = monthly * sc.discount / 10
  const sales = beforeDiscount * sc.discount / 10
  const minDiscount = beforeDiscount > 0 ? (10 * rent) / beforeDiscount : Infinity
  const minLoad = atFullLoad > 0 ? (100 * rent) / atFullLoad : Infinity
  return { rent, baseRent, sales, net: sales - rent, weight, inputPrice, effectiveCache, beforeDiscount, minDiscount, minLoad }
}

export function formatThreshold(value: number, max: number, unit: string): string {
  if (!Number.isFinite(value)) return '无收入'
  const rounded = Math.ceil(value * 100 * (1 - 4 * Number.EPSILON)) / 100
  return rounded > max ? `超过 ${max}${unit}` : `${fmtNumber(rounded)}${unit}`
}
