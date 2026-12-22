<template>
  <div class="page-container">
    <!-- 欢迎横幅 -->
    <div class="welcome-banner">
      <div>
        <h2>{{ greeting }}，{{ store.displayName }}</h2>
        <p>{{ todayText }} · 欢迎使用智慧图书馆管理系统，祝您工作顺利！</p>
      </div>
      <div class="banner-date">
        <span class="date-num">{{ dayNum }}</span>
        <span class="date-rest">{{ monthText }} · {{ weekText }}</span>
      </div>
    </div>

    <!-- 统计卡片 -->
    <div class="stat-grid">
      <div v-for="card in statCards" :key="card.label" class="stat-card" :class="card.theme">
        <div class="stat-icon">
          <el-icon :size="26"><component :is="card.icon" /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ card.value }}</div>
          <div class="stat-label">{{ card.label }}</div>
        </div>
        <div class="stat-trend" v-if="card.trend">{{ card.trend }}</div>
      </div>
    </div>

    <!-- 图表区 -->
    <div class="chart-grid">
      <div class="glass-card chart-card chart-wide">
        <div class="chart-head">
          <span class="chart-title">近30天借阅趋势</span>
          <el-tag size="small" effect="plain">次/天</el-tag>
        </div>
        <div ref="trendRef" class="chart-body"></div>
      </div>
      <div class="glass-card chart-card">
        <div class="chart-head">
          <span class="chart-title">馆藏分类分布</span>
        </div>
        <div ref="pieRef" class="chart-body"></div>
      </div>
    </div>

    <div class="glass-card chart-card">
      <div class="chart-head">
        <span class="chart-title">热门图书 TOP5</span>
      </div>
      <div ref="hotRef" class="chart-body chart-hot"></div>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { statsApi } from '@/api'
import { useUserStore } from '@/stores/user'

const store = useUserStore()
const trendRef = ref()
const pieRef = ref()
const hotRef = ref()
const data = ref(null)

const charts = []

const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 6) return '夜深了'
  if (h < 12) return '上午好'
  if (h < 18) return '下午好'
  return '晚上好'
})

const now = new Date()
const dayNum = String(now.getDate()).padStart(2, '0')
const monthText = `${now.getFullYear()}年${now.getMonth() + 1}月`
const weekText = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六'][now.getDay()]
const todayText = `${monthText}${dayNum}日`

const statCards = computed(() => {
  if (!data.value) return []
  const d = data.value
  return [
    { label: '馆藏图书', value: d.total_books, icon: 'Notebook', theme: 'blue', trend: `可借 ${d.available_books} 册` },
    { label: '在借数量', value: d.active_borrows, icon: 'Tickets', theme: 'cyan', trend: `今日借出 ${d.today_borrows}` },
    { label: '逾期未还', value: d.overdue_borrows, icon: 'AlarmClock', theme: 'red', trend: '需及时催还' },
    { label: '注册用户', value: d.total_users, icon: 'UserFilled', theme: 'green', trend: `活跃 ${d.active_users}` },
    { label: '图书分类', value: d.total_categories, icon: 'Collection', theme: 'gold' },
    { label: '累计罚款', value: `¥${d.total_fines.toFixed(2)}`, icon: 'Money', theme: 'purple', trend: `今日归还 ${d.today_returns}` },
  ]
})

function renderTrend() {
  const chart = echarts.init(trendRef.value)
  const d = data.value
  chart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 40, right: 20, top: 30, bottom: 30 },
    xAxis: {
      type: 'category',
      data: d.borrow_trend.map((x) => x.date.slice(5)),
      axisLine: { lineStyle: { color: '#d9e2ef' } },
      axisLabel: { color: '#8a97ad', interval: 4 },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      splitLine: { lineStyle: { color: '#eef1f6' } },
      axisLabel: { color: '#8a97ad' },
    },
    series: [
      {
        name: '借出',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 6,
        data: d.borrow_trend.map((x) => x.count),
        lineStyle: { width: 3, color: '#2563eb' },
        itemStyle: { color: '#2563eb' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(37, 99, 235, 0.28)' },
            { offset: 1, color: 'rgba(37, 99, 235, 0.02)' },
          ]),
        },
      },
    ],
  })
  charts.push(chart)
}

function renderPie() {
  const chart = echarts.init(pieRef.value)
  const d = data.value
  chart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c} 本 ({d}%)' },
    legend: { bottom: 0, textStyle: { color: '#8a97ad', fontSize: 12 } },
    series: [
      {
        type: 'pie',
        radius: ['42%', '68%'],
        center: ['50%', '45%'],
        avoidLabelOverlap: true,
        itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
        label: { show: false },
        emphasis: { label: { show: true, fontSize: 14, fontWeight: 'bold' } },
        data: d.category_distribution,
        color: ['#2563eb', '#f5c542', '#10b981', '#f43f5e', '#8b5cf6', '#06b6d4', '#f97316', '#64748b'],
      },
    ],
  })
  charts.push(chart)
}

function renderHot() {
  const chart = echarts.init(hotRef.value)
  const d = data.value
  chart.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 8, right: 40, top: 12, bottom: 8, containLabel: true },
    xAxis: { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: '#eef1f6' } }, axisLabel: { color: '#8a97ad' } },
    yAxis: {
      type: 'category',
      data: d.hot_books.map((x) => x.name),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: '#44546f', width: 100, overflow: 'truncate' },
    },
    series: [
      {
        type: 'bar',
        data: d.hot_books.map((x) => x.value),
        barWidth: 18,
        itemStyle: {
          borderRadius: [0, 9, 9, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: '#2563eb' },
            { offset: 1, color: '#60a5fa' },
          ]),
        },
        label: { show: true, position: 'right', color: '#44546f' },
      },
    ],
  })
  charts.push(chart)
}

function onResize() {
  charts.forEach((c) => c.resize())
}

onMounted(async () => {
  const res = await statsApi.dashboard()
  data.value = res.data
  await Promise.resolve()
  renderTrend()
  renderPie()
  renderHot()
  window.addEventListener('resize', onResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', onResize)
  charts.forEach((c) => c.dispose())
})
</script>

<style scoped>
/* 欢迎横幅 */
.welcome-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24px 28px;
  border-radius: 14px;
  background: linear-gradient(120deg, #12315f 0%, #1d4ed8 60%, #2563eb 100%);
  color: #fff;
  box-shadow: 0 10px 30px rgba(29, 78, 216, 0.3);
  margin-bottom: 20px;
  position: relative;
  overflow: hidden;
}
.welcome-banner::after {
  content: '';
  position: absolute;
  right: -60px;
  top: -60px;
  width: 220px;
  height: 220px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.12), transparent 70%);
}
.welcome-banner h2 {
  margin: 0 0 6px;
  font-size: 22px;
}
.welcome-banner p {
  margin: 0;
  color: #bcd0f5;
  font-size: 13px;
}
.banner-date {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  position: relative;
  z-index: 2;
}
.date-num {
  font-size: 42px;
  font-weight: 700;
  line-height: 1;
}
.date-rest {
  color: #bcd0f5;
  font-size: 12px;
  margin-top: 4px;
}

/* 统计卡片 */
.stat-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}
.stat-card {
  position: relative;
  border-radius: var(--card-radius);
  padding: 20px 18px;
  color: #fff;
  overflow: hidden;
  box-shadow: var(--card-shadow);
  transition: transform 0.25s ease, box-shadow 0.25s ease;
}
.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--card-shadow-hover);
}
.stat-card .stat-icon {
  position: absolute;
  right: 14px;
  top: 14px;
  opacity: 0.25;
}
.stat-value {
  font-size: 26px;
  font-weight: 700;
  line-height: 1.2;
}
.stat-label {
  font-size: 13px;
  opacity: 0.9;
  margin-top: 6px;
}
.stat-trend {
  position: absolute;
  right: 14px;
  bottom: 12px;
  font-size: 11px;
  opacity: 0.85;
}
.stat-card.blue { background: linear-gradient(135deg, #2563eb, #1e40af); }
.stat-card.cyan { background: linear-gradient(135deg, #06b6d4, #0e7490); }
.stat-card.red { background: linear-gradient(135deg, #f43f5e, #be123c); }
.stat-card.green { background: linear-gradient(135deg, #10b981, #047857); }
.stat-card.gold { background: linear-gradient(135deg, #f5c542, #b45309); }
.stat-card.purple { background: linear-gradient(135deg, #8b5cf6, #6d28d9); }

/* 图表 */
.chart-grid {
  display: grid;
  grid-template-columns: 3fr 2fr;
  gap: 16px;
  margin-bottom: 16px;
}
.chart-card {
  padding: 18px 20px;
}
.chart-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}
.chart-title {
  font-size: 15px;
  font-weight: 600;
  color: #16233c;
}
.chart-body {
  height: 320px;
}
.chart-hot {
  height: 260px;
}

@media (max-width: 1400px) {
  .stat-grid {
    grid-template-columns: repeat(3, 1fr);
  }
  .chart-grid {
    grid-template-columns: 1fr;
  }
}
</style>
