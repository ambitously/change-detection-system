<template>
  <div class="home-container">
    <!-- 欢迎卡片 -->
    <el-card class="welcome-card">
      <h1>欢迎回来！</h1>
      <p>今天是 {{ currentDate }}，系统运行正常</p>
    </el-card>

    <!-- 快捷操作 -->
    <el-card class="actions-card">
      <template #header>快捷操作</template>
      <div class="actions-grid">
        <el-button v-for="action in actions" :key="action.name" @click="handleAction(action.path)">
          {{ action.name }}
        </el-button>
      </div>
    </el-card>

    <!-- 状态卡片 -->
    <div class="status-row">
      <el-card class="status-card">
        <template #header>GPU 状态</template>
        <div class="status-content">
          <p>{{ gpuInfo.name || '检测中...' }}</p>
          <el-progress :percentage="gpuInfo.load || 0" :format="(p: number) => `使用率: ${p}%`" />
          <el-progress :percentage="gpuInfo.memory_percent || 0" :format="(p: number) => `显存: ${p}%`" />
          <p class="temp">温度: {{ gpuInfo.temperature || '--' }}°C</p>
        </div>
      </el-card>

      <el-card class="status-card">
        <template #header>系统路径</template>
        <div class="status-content">
          <p>训练日志: logs/</p>
          <p>可视化结果: vis/</p>
          <p>配置文件: configs/</p>
          <p>数据集: data/</p>
        </div>
      </el-card>
    </div>

    <!-- 最近活动 -->
    <el-card class="activity-card">
      <template #header>最近活动</template>
      <div class="activity-list">
        <p v-for="(item, index) in activities" :key="index">
          • {{ item.time }}  {{ item.name }}
        </p>
        <p v-if="activities.length === 0">暂无历史记录</p>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'

const router = useRouter()

const currentDate = new Date().toLocaleDateString('zh-CN', {
  year: 'numeric',
  month: 'long',
  day: 'numeric',
})

const gpuInfo = ref({
  name: '未检测到',
  load: 0,
  memory_percent: 0,
  temperature: 0,
  available: false,
})

const activities = ref([
  { time: '14:30', name: '训练完成: FIMP模型' },
  { time: '10:15', name: '新数据集导入: UC_Merced' },
  { time: '09:45', name: '系统更新完成' },
])

const actions = [
  { name: '新建训练', path: '/train' },
  { name: '历史训练', path: '/analysis' },
  { name: '数据集预处理', path: '/dataset' },
  { name: '快速测试', path: '/analysis' },
  { name: '快速推理', path: '/inference' },
  { name: '生成可视化', path: '/visualize' },
  { name: '切换模型', path: '/model' },
  { name: '对比算法', path: '/analysis' },
]

const handleAction = (path: string) => {
  router.push(path)
}

// 获取GPU信息
const fetchGpuInfo = async () => {
  try {
    const response = await axios.get('/api/system/info')
    if (response.data.gpu && response.data.gpu.available !== false) {
      gpuInfo.value = {
        name: response.data.gpu.name || '未知',
        load: Math.round(response.data.gpu.load || 0),
        memory_percent: Math.round(response.data.gpu.memory_percent || 0),
        temperature: response.data.gpu.temperature || 0,
        available: true,
      }
    } else {
      gpuInfo.value.name = '后端未启动，无法检测'
    }
  } catch (error) {
    gpuInfo.value.name = '后端未启动，点击"测试连接"检查'
  }
}

onMounted(() => {
  fetchGpuInfo()
  // 每5秒更新一次
  setInterval(fetchGpuInfo, 5000)
})
</script>

<style scoped>
.home-container {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.welcome-card {
  background: var(--gradient-primary) !important;
  position: relative;
  overflow: hidden;
}

.welcome-card::before {
  content: '';
  position: absolute;
  top: -50%;
  right: -50%;
  width: 100%;
  height: 100%;
  background: radial-gradient(circle, rgba(255,255,255,0.1) 0%, transparent 70%);
  animation: float 6s ease-in-out infinite;
}

@keyframes float {
  0%, 100% {
    transform: translate(0, 0);
  }
  50% {
    transform: translate(-20px, 20px);
  }
}

.welcome-card h1 {
  color: white;
  margin-bottom: 8px;
  font-size: 28px;
  font-weight: 700;
  text-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.welcome-card p {
  color: rgba(255, 255, 255, 0.9);
  font-size: 14px;
}

.actions-card .el-card__header {
  color: var(--primary-color) !important;
}

.actions-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.actions-grid .el-button {
  background: var(--gradient-primary) !important;
  border: none !important;
  color: white !important;
  padding: 20px;
  font-weight: 600;
  font-size: 14px;
  position: relative;
  overflow: hidden;
  transition: all 0.4s cubic-bezier(0.25, 0.8, 0.25, 1);
  border-radius: 12px !important;
  min-height: 70px;
  margin: 0;
  box-sizing: border-box;
}

.actions-grid .el-button::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.4), transparent);
  transition: left 0.6s ease;
}

.actions-grid .el-button:hover::before {
  left: 100%;
}

.actions-grid .el-button:hover {
  transform: translateY(-6px) scale(1.02);
  box-shadow: 0 12px 30px rgba(99, 102, 241, 0.4);
}

.actions-grid .el-button:active {
  transform: translateY(-2px) scale(0.98);
}

/* 按钮发光效果 */
.actions-grid .el-button::after {
  content: '';
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(circle, rgba(255,255,255,0.1) 0%, transparent 60%);
  opacity: 0;
  transition: opacity 0.3s ease;
}

.actions-grid .el-button:hover::after {
  opacity: 1;
  animation: pulse 1.5s infinite;
}

@keyframes pulse {
  0% {
    transform: scale(0.8);
    opacity: 0.5;
  }
  50% {
    transform: scale(1.2);
    opacity: 0.3;
  }
  100% {
    transform: scale(0.8);
    opacity: 0.5;
  }
}

.status-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.status-content {
  color: var(--text-secondary);
}

.status-content p {
  margin-bottom: 12px;
}

.temp {
  color: var(--success-color);
  font-weight: 600;
}

.activity-list p {
  color: var(--text-secondary);
  line-height: 2;
}

/* 进度条文字颜色 */
:deep(.el-progress__text) {
  color: var(--text-primary) !important;
  min-width: 50px;
}

:deep(.el-progress-bar__innerText) {
  color: var(--text-primary) !important;
}
</style>