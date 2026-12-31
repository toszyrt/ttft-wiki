<script setup lang="ts">
import { graph } from '../data'
const p = graph.scenario
</script>

<template>
  <p class="iw-page-lead">
    所有部署方案的默认月度回本测算均遵循以下统一基准假设；你可以在任意方案页或<a :href="$u('/pricing/')">价格总览页</a>使用顶部“临时回本试算”栏做内存级敏感度分析。
  </p>

  <table>
    <thead>
      <tr>
        <th style="text-align:left;">假设参数</th>
        <th style="text-align:right;">默认基准值</th>
        <th style="text-align:left;">说明</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>统计基准日期 (<code>as_of</code>)</td>
        <td class="iw-num">{{ p.as_of }}</td>
        <td>官方 API 价目表与硬件月租的采信日期</td>
      </tr>
      <tr>
        <td>每月计费天数 (<code>days</code>)</td>
        <td class="iw-num">{{ p.days }} 天</td>
        <td>按 <code>{{ p.days }} × 86,400 s</code> 换算月度可用秒数</td>
      </tr>
      <tr>
        <td>对外售价折扣 (<code>discount</code>)</td>
        <td class="iw-num">{{ p.discount }} 折</td>
        <td>相对于官方 API 目录价的实际结算折扣</td>
      </tr>
      <tr>
        <td>全月等效利用率 (<code>utilization</code>)</td>
        <td class="iw-num">{{ p.utilization }}%</td>
        <td>实测稳态吞吐在自然月内的平均负载占比</td>
      </tr>
      <tr>
        <td>前缀缓存命中占比 (<code>cache</code>)</td>
        <td class="iw-num">{{ p.cache }}%</td>
        <td>默认优先采用各方案实测命中率；未测或勾选覆盖时采用此值</td>
      </tr>
      <tr>
        <td>高峰时段占比 (<code>peak</code>)</td>
        <td class="iw-num">{{ p.peak }}%</td>
        <td>对分峰谷定价的厂商，用于加权计算实际成交价</td>
      </tr>
    </tbody>
  </table>

  <h2>核心计算口径</h2>
  <ul>
    <li><strong>加权输入单价</strong>：<code>(1 - cache) × 输入原价 + cache × 缓存命中价</code></li>
    <li><strong>峰谷权重</strong>：未区分峰谷的厂商权重为 <code>1</code>；区分峰谷时为 <code>peak + (1 - peak) × offpeak</code></li>
    <li><strong>满载月产值</strong>：<code>((input_tps × 加权输入单价 + output_tps × 输出单价) / 10^6) × days × 86400 × 峰谷权重</code></li>
    <li><strong>预计月销售额</strong>：<code>满载月产值 × utilization × (discount / 10)</code></li>
    <li><strong>扣租月余额</strong>：<code>预计月销售额 − 方案折算月租</code></li>
  </ul>
</template>
