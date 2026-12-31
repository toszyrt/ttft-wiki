import assert from 'node:assert/strict'
import { describe, it } from 'node:test'
import {
  computeEconomics,
  formatMoney,
  formatThreshold,
  formatTokenRate,
} from '../site/.vitepress/theme/economics.ts'

describe('ROI economics engine', () => {
  const baseScenario = {
    days: 30,
    discount: 3.5,
    gpuDiscount: 10,
    utilization: 100,
    cacheOverride: false,
    cache: 95,
    peak: 40,
  }

  it('calculates offpeak-weighted monthly revenue, net profit, and break-even thresholds', () => {
    const res = computeEconomics({
      rate: { input: 2, cached: 0.04, output: 8, offpeak: 0.5 },
      run: { input_tps: 4_540_000, output_tps: 42_920, cache_hit_rate: 95.2 },
      rentMonth: 480_000,
      nodes: 1,
      gpusPerNode: 8,
      hwGpuCount: 8,
      scenario: baseScenario,
    })

    // Peak 40% * 1.0 + Offpeak 60% * 0.5 = 0.7
    assert.ok(Math.abs(res.weight - 0.7) < 1e-9)
    // Effective cache uses measured run.cache_hit_rate (95.2%) when cacheOverride=false
    assert.equal(res.effectiveCache, 95.2)
    assert.equal(res.rent, 480_000)
    assert.ok(res.sales > 0)
    assert.equal(res.net, res.sales - res.rent)
    // Break-even check: at minDiscount, sales == rent
    const salesAtMinDisc = res.beforeDiscount * (res.minDiscount / 10)
    assert.ok(Math.abs(salesAtMinDisc - res.rent) < 1e-6)
  })

  it('respects cacheOverride, GPU rent discount, and partial-node GPU share', () => {
    const partial = computeEconomics({
      rate: { input: 0.8, cached: 0.23, output: 2.8, offpeak: null },
      run: { input_tps: 500_000, output_tps: 1_400, cache_hit_rate: 94.47 },
      rentMonth: 33_000,
      nodes: 1,
      gpusPerNode: 4,
      hwGpuCount: 8,
      fullNode: false,
      scenario: { ...baseScenario, gpuDiscount: 8, cacheOverride: true, cache: 50 },
    })

    assert.equal(partial.weight, 1)
    assert.equal(partial.baseRent, 16_500)
    assert.equal(partial.rent, 13_200)
    assert.equal(partial.effectiveCache, 50)
    assert.ok(Math.abs(partial.inputPrice - (0.5 * 0.8 + 0.5 * 0.23)) < 1e-9)

    const full = computeEconomics({
      rate: { input: 0.8, cached: 0.23, output: 2.8, offpeak: null },
      run: { input_tps: 500_000, output_tps: 1_400, cache_hit_rate: 94.47 },
      rentMonth: 33_000,
      nodes: 1,
      gpusPerNode: 4,
      hwGpuCount: 8,
      fullNode: true,
      scenario: { ...baseScenario, gpuDiscount: 8, cacheOverride: true, cache: 50 },
    })
    assert.equal(full.baseRent, 33_000)
    assert.equal(full.rent, 26_400)
  })

  it('handles zero-revenue Infinity break-even thresholds safely', () => {
    const zero = computeEconomics({
      rate: { input: 2, cached: 0.1, output: 8 },
      run: { input_tps: 0, output_tps: 0, cache_hit_rate: 90 },
      rentMonth: 100_000,
      nodes: 1,
      gpusPerNode: 8,
      hwGpuCount: 8,
      scenario: baseScenario,
    })
    assert.equal(zero.minDiscount, Infinity)
    assert.equal(formatThreshold(zero.minDiscount, 10, ' 折'), '无收入')
    assert.equal(formatThreshold(12.5, 10, ' 折'), '超过 10 折')
    assert.equal(formatThreshold(3.211, 10, ' 折'), '3.22 折')
  })

  it('formats CNY and USD currency amounts cleanly', () => {
    assert.equal(formatMoney(480_000, 'CNY', 7.2), '¥480,000')
    assert.equal(formatMoney(-12_500, 'CNY', 7.2), '−¥12,500')
    assert.equal(formatMoney(72_000, 'USD', 7.2), '$10,000')
    assert.equal(formatTokenRate(7.2, 'USD', 7.2), '$1')
    assert.equal(formatTokenRate(2, 'CNY', 7.2), '¥2')
  })
})
