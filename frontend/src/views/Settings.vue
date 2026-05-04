<template>
  <div class="settings-container">
    <h1 class="page-title">系统设置</h1>
    
    <!-- 主题切换 -->
    <el-card class="card">
      <template #header>主题配色</template>
      
      <!-- 白天/黑夜模式切换 -->
      <div class="mode-switch">
        <span class="mode-label" :class="{ active: !isLightMode }">深夜模式</span>
        <el-switch 
          v-model="isLightMode"
          @change="toggleMode"
          active-color="#67C23A"
          inactive-color="#409EFF"
          :active-value="true"
          :inactive-value="false"
        />
        <span class="mode-label" :class="{ active: isLightMode }">白天模式</span>
      </div>

      <!-- 深夜主题 -->
      <div v-if="!isLightMode" class="theme-section">
        <h4 class="section-title">深夜配色方案</h4>
        <div class="theme-options">
          <div 
            v-for="theme in darkThemes" 
            :key="theme.name"
            class="theme-card"
            :class="{ active: currentTheme === theme.name }"
            @click="changeTheme(theme.name)"
          >
            <div class="theme-preview" :style="theme.style"></div>
            <div class="theme-name">{{ theme.label }}</div>
          </div>
        </div>
      </div>

      <!-- 白天主题 -->
      <div v-if="isLightMode" class="theme-section">
        <h4 class="section-title">白天配色方案（参考Art Design Pro）</h4>
        <div class="theme-options">
          <div 
            v-for="theme in lightThemes" 
            :key="theme.name"
            class="theme-card light"
            :class="{ active: currentTheme === theme.name }"
            @click="changeTheme(theme.name)"
          >
            <div class="theme-preview" :style="theme.style"></div>
            <div class="theme-name">{{ theme.label }}</div>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 路径配置 -->
    <el-card class="card">
      <template #header>
        <div class="card-header">
          <span>路径配置</span>
          <el-button type="primary" @click="saveConfig" :loading="saving">
            保存配置
          </el-button>
        </div>
      </template>
      
      <el-form label-position="top" class="config-form">
        <el-form-item label="算法项目根目录">
          <div class="path-input-group">
            <el-input 
              v-model="config.algorithm_root" 
              placeholder="选择你的算法项目根目录"
            />
            <el-button @click="selectPath('algorithm_root')">选择</el-button>
          </div>
          <div class="path-hint">包含 train.py, test.py, data/, logs/ 的目录</div>
        </el-form-item>

        <el-form-item label="数据集目录">
          <div class="path-input-group">
            <el-input 
              v-model="config.data_dir" 
              placeholder="数据集存放目录"
            />
            <el-button @click="selectPath('data_dir')">选择</el-button>
          </div>
        </el-form-item>

        <el-form-item label="日志目录">
          <div class="path-input-group">
            <el-input 
              v-model="config.logs_dir" 
              placeholder="训练日志和权重保存目录"
            />
            <el-button @click="selectPath('logs_dir')">选择</el-button>
          </div>
        </el-form-item>

        <el-form-item label="可视化输出目录">
          <div class="path-input-group">
            <el-input 
              v-model="config.vis_dir" 
              placeholder="推理结果输出目录"
            />
            <el-button @click="selectPath('vis_dir')">选择</el-button>
          </div>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 快捷操作 -->
    <el-card class="card">
      <template #header>快捷操作</template>
      <div class="quick-actions">
        <el-button @click="resetToDefault">重置路径</el-button>
        <el-button @click="autoDetect">自动检测</el-button>
        <el-button @click="testConnection">测试连接</el-button>
      </div>
    </el-card>

    <!-- 路径选择对话框 -->
    <el-dialog 
      v-model="showBrowser" 
      title="选择路径"
      width="70%"
    >
      <div class="file-browser">
        <div class="browser-header">
          <el-button 
            v-for="drive in drives" 
            :key="drive.path"
            @click="navigateTo(drive.path)"
            size="small"
          >
            {{ drive.name }}
          </el-button>
        </div>
        
        <div class="current-path">
          <span>当前路径:</span>
          <span class="path-text">{{ currentPath }}</span>
        </div>

        <el-table 
          :data="fileItems" 
          @row-dblclick="handleDoubleClick"
          height="350"
        >
          <el-table-column width="50">
            <template #default="{ row }">
              {{ row.is_dir ? '📁' : '📄' }}
            </template>
          </el-table-column>
          <el-table-column prop="name" label="名称" />
          <el-table-column label="操作" width="80">
            <template #default="{ row }">
              <el-button size="small" @click="selectItem(row)">选择</el-button>
            </template>
          </el-table-column>
        </el-table>

        <div class="browser-footer">
          <el-button @click="navigateUp">上一级</el-button>
          <el-input 
            v-model="inputPath" 
            placeholder="粘贴路径后按回车"
            @keyup.enter="navigateTo(inputPath)"
          />
          <el-button @click="pasteInputPath">粘贴</el-button>
          <el-button @click="navigateTo(inputPath)">前往</el-button>
        </div>
      </div>

      <template #footer>
        <el-button @click="showBrowser = false">取消</el-button>
        <el-button type="primary" @click="confirmSelection">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'

// 深夜主题 - 柔和配色
const darkThemes = [
  {
    name: 'purple',
    label: '紫蓝渐变',
    style: {
      background: 'linear-gradient(180deg, #12121f 0%, #7c8cf0 100%)'
    }
  },
  {
    name: 'blue',
    label: '深海蓝',
    style: {
      background: 'linear-gradient(180deg, #0f1520 0%, #5a9fd4 100%)'
    }
  },
  {
    name: 'green',
    label: '翠绿渐变',
    style: {
      background: 'linear-gradient(180deg, #0f1a14 0%, #5cb89a 100%)'
    }
  },
  {
    name: 'orange',
    label: '暖杏',
    style: {
      background: 'linear-gradient(180deg, #1a1612 0%, #d4a06a 100%)'
    }
  },
  {
    name: 'dark',
    label: '纯黑夜',
    style: {
      background: 'linear-gradient(180deg, #0d0d14 0%, #9d8ef0 100%)'
    }
  },
  {
    name: 'cyan',
    label: '青蓝科技',
    style: {
      background: 'linear-gradient(180deg, #0f1820 0%, #5ac8d8 100%)'
    }
  }
]

// 白天主题（参考Art Design Pro）
const lightThemes = [
  {
    name: 'light',
    label: '清爽白',
    style: {
      background: 'linear-gradient(180deg, #f5f7fa 0%, #ffffff 100%)'
    }
  },
  {
    name: 'light-blue',
    label: '莫兰迪蓝',
    style: {
      background: 'linear-gradient(180deg, #f0f4f8 0%, #ffffff 100%)'
    }
  },
  {
    name: 'light-green',
    label: '薄荷绿',
    style: {
      background: 'linear-gradient(180deg, #f0f7f4 0%, #ffffff 100%)'
    }
  },
  {
    name: 'light-orange',
    label: '暖杏',
    style: {
      background: 'linear-gradient(180deg, #faf5f0 0%, #ffffff 100%)'
    }
  },
  {
    name: 'light-pink',
    label: '藕粉',
    style: {
      background: 'linear-gradient(180deg, #faf5f7 0%, #ffffff 100%)'
    }
  },
  {
    name: 'light-purple',
    label: '雾紫',
    style: {
      background: 'linear-gradient(180deg, #f5f3f9 0%, #ffffff 100%)'
    }
  }
]

const currentTheme = ref(localStorage.getItem('theme') || 'purple')
const isLightMode = ref(localStorage.getItem('theme')?.startsWith('light') || false)

// 配置
const config = reactive({
  algorithm_root: '',
  data_dir: '',
  logs_dir: '',
  vis_dir: '',
})

const saving = ref(false)
const showBrowser = ref(false)
const currentPath = ref('')
const selectedPath = ref('')
const fileItems = ref<any[]>([])
const drives = ref<any[]>([])
const currentField = ref('')
const inputPath = ref('')

// 切换白天/黑夜模式
const toggleMode = (value: boolean) => {
  if (value) {
    // 切换到白天模式，默认使用light主题
    changeTheme('light')
  } else {
    // 切换到深夜模式，默认使用purple主题
    changeTheme('purple')
  }
}

// 切换主题
const changeTheme = (themeName: string) => {
  currentTheme.value = themeName
  localStorage.setItem('theme', themeName)
  isLightMode.value = themeName.startsWith('light')
  applyTheme(themeName)
  
  const allThemes = [...darkThemes, ...lightThemes]
  const theme = allThemes.find(t => t.name === themeName)
  ElMessage.success(`已切换到${theme?.label || themeName}主题`)
}

// 应用主题 - 设置data-theme属性
const applyTheme = (themeName: string) => {
  // 设置HTML的data-theme属性
  document.documentElement.setAttribute('data-theme', themeName)
  
  // 同时更新body的背景
  const body = document.body
  body.style.transition = 'background 0.5s ease'
}

// 加载配置
const loadConfig = async () => {
  try {
    const response = await axios.get('/api/config')
    Object.assign(config, response.data)
  } catch (error) {
    // 后端不可用时使用默认配置
    console.log('后端不可用，使用本地配置')
    const stored = localStorage.getItem('path_config')
    if (stored) {
      Object.assign(config, JSON.parse(stored))
    }
  }
}

// 保存配置
const saveConfig = async () => {
  saving.value = true
  try {
    await axios.post('/api/config', config)
    ElMessage.success('配置已保存到服务器')
  } catch (error) {
    // 保存到本地
    localStorage.setItem('path_config', JSON.stringify(config))
    ElMessage.success('配置已保存到本地')
  }
  saving.value = false
}

// 选择路径
const selectPath = (field: string) => {
  currentField.value = field
  const startPath = (config as any)[field] || 'D:\\'
  loadFiles(startPath)
  showBrowser.value = true
}

// 加载文件列表
const loadFiles = async (path: string) => {
  try {
    const response = await axios.get('/api/filesystem/browse', {
      params: { path }
    })
    currentPath.value = response.data.path
    fileItems.value = response.data.items || []
    selectedPath.value = path
    inputPath.value = response.data.path  // 同步输入框
  } catch (error) {
    // 后端不可用，显示空列表
    currentPath.value = path
    fileItems.value = []
    selectedPath.value = path
    inputPath.value = path
  }
}

// 加载盘符 - 直接使用默认盘符，不依赖后端
const loadDrives = () => {
  drives.value = [
    { name: 'C盘', path: 'C:\\' },
    { name: 'D盘', path: 'D:\\' },
    { name: 'E盘', path: 'E:\\' },
    { name: 'F盘', path: 'F:\\' },
  ]
}

const navigateTo = (path: string) => loadFiles(path)

const navigateUp = () => {
  const parts = currentPath.value.split('\\')
  parts.pop()
  const parent = parts.join('\\')
  if (parent) loadFiles(parent + '\\')
}

const handleDoubleClick = (row: any) => {
  if (row.is_dir) loadFiles(row.path)
  else selectItem(row)
}

const selectItem = (item: any) => {
  selectedPath.value = item.path
}

// 粘贴输入框路径
const pasteInputPath = async () => {
  try {
    const text = await navigator.clipboard.readText()
    if (text) {
      inputPath.value = text.trim()
      loadFiles(text.trim())
      ElMessage.success('已粘贴并跳转')
    }
  } catch (error) {
    ElMessage.warning('无法读取剪贴板')
  }
}

const confirmSelection = () => {
  if (selectedPath.value) {
    (config as any)[currentField.value] = selectedPath.value
  }
  showBrowser.value = false
}

// 快捷操作
const resetToDefault = () => {
  config.algorithm_root = 'D:\\USE\\heu\\paper\\code\\front-end\\front-end'
  config.data_dir = ''
  config.logs_dir = ''
  config.vis_dir = ''
  ElMessage.success('已重置为默认配置')
}

const autoDetect = () => {
  if (config.algorithm_root) {
    config.data_dir = config.algorithm_root + '\\data'
    config.logs_dir = config.algorithm_root + '\\logs'
    config.vis_dir = config.algorithm_root + '\\vis'
    ElMessage.success('已自动填充默认路径')
  } else {
    ElMessage.warning('请先设置算法根目录')
  }
}

const testConnection = async () => {
  try {
    const response = await axios.get('/')
    ElMessage.success(`连接成功: ${response.data.message}`)
  } catch {
    ElMessage.warning('后端未启动，配置将保存到本地')
  }
}

onMounted(() => {
  loadConfig()
  loadDrives()
  // 应用保存的主题
  applyTheme(currentTheme.value)
})
</script>

<style scoped>
.settings-container {
  padding: 0;
}

.page-title {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  font-size: 28px;
  font-weight: 800;
  margin-bottom: 24px;
}

.card {
  background: rgba(255, 255, 255, 0.05) !important;
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.1) !important;
  margin-bottom: 20px;
}

.card :deep(.el-card__header) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  font-weight: 600;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1) !important;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 模式切换 */
.mode-switch {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  margin-bottom: 24px;
  padding: 16px;
  background: var(--bg-card);
  border-radius: 12px;
}

.mode-label {
  color: var(--text-muted);
  font-size: 14px;
  transition: all 0.3s ease;
}

.mode-label.active {
  color: var(--primary-color);
  font-weight: 600;
}

/* 主题区域 */
.theme-section {
  margin-top: 16px;
}

.section-title {
  color: var(--text-secondary);
  font-size: 14px;
  margin-bottom: 16px;
  padding-left: 8px;
  border-left: 3px solid var(--primary-color);
}

/* 主题选择 */
.theme-options {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 16px;
}

.theme-card {
  cursor: pointer;
  padding: 12px;
  border-radius: 12px;
  border: 2px solid var(--border-color);
  transition: all 0.3s ease;
  text-align: center;
  background: var(--bg-card);
}

.theme-card:hover {
  transform: translateY(-4px);
  border-color: var(--primary-color);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.theme-card.active {
  border-color: var(--primary-color);
  box-shadow: 0 0 15px var(--primary-color);
}

.theme-card.light {
  background: #ffffff;
  border-color: #e4e7ed;
}

.theme-card.light:hover {
  border-color: #5b8def;
}

.theme-card.light.active {
  border-color: #5b8def;
  box-shadow: 0 0 15px rgba(91, 141, 239, 0.4);
}

.theme-preview {
  width: 100%;
  height: 60px;
  border-radius: 8px;
  margin-bottom: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.theme-name {
  color: var(--text-primary);
  font-size: 12px;
  font-weight: 500;
}

/* 路径配置 */
.config-form :deep(.el-form-item__label) {
  color: var(--text-secondary) !important;
}

.path-input-group {
  display: flex;
  gap: 8px;
}

.path-hint {
  color: var(--text-muted);
  font-size: 12px;
  margin-top: 4px;
}

.quick-actions {
  display: flex;
  gap: 12px;
}

/* 文件浏览器 */
.file-browser {
  background: var(--bg-input);
  border-radius: 8px;
  padding: 16px;
}

.current-path {
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--bg-secondary);
  padding: 8px 12px;
  border-radius: 6px;
  color: var(--text-secondary);
  margin-bottom: 12px;
}

.current-path span {
  white-space: nowrap;
  color: var(--text-muted);
}

.current-path .path-text {
  color: var(--text-primary);
  word-break: break-all;
}

.browser-header {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
  flex-wrap: wrap;
  align-items: center;
}

.path-input-inline {
  flex: 1;
  min-width: 200px;
}

.browser-footer {
  display: flex;
  gap: 12px;
  margin-top: 12px;
}

/* 表格 - 保留默认悬停效果，只改颜色 */
.file-browser :deep(.el-table) {
  --el-table-bg-color: var(--bg-card);
  --el-table-tr-bg-color: var(--bg-card);
  --el-table-row-hover-bg-color: var(--bg-card-hover);
  --el-table-header-bg-color: var(--bg-secondary);
  --el-table-header-text-color: var(--primary-color);
  --el-table-text-color: var(--text-primary);
  --el-table-border-color: var(--border-color);
}

.file-browser :deep(.el-table__row) {
  background: var(--bg-card) !important;
}

.file-browser :deep(.el-table__row:hover > td) {
  background: var(--bg-card-hover) !important;
}

.file-browser :deep(.el-table th.el-table__cell) {
  background: var(--bg-secondary) !important;
  color: var(--primary-color) !important;
}

.file-browser :deep(.el-table td.el-table__cell) {
  color: var(--text-primary) !important;
}

/* 输入框 */
.file-browser :deep(.el-input__wrapper) {
  background: var(--bg-input) !important;
  border: 1px solid var(--border-color) !important;
  box-shadow: none !important;
}

.file-browser :deep(.el-input__inner) {
  color: var(--text-primary) !important;
}

/* 按钮 */
.file-browser :deep(.el-button) {
  background: var(--bg-card) !important;
  border: 1px solid var(--border-color) !important;
  color: var(--text-primary) !important;
}

.file-browser :deep(.el-button:hover) {
  border-color: var(--primary-color) !important;
  color: var(--primary-color) !important;
}
</style>