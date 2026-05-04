<template>
  <div class="path-browser">
    <!-- 路径输入框 -->
    <div class="path-input-row">
      <el-input 
        :model-value="modelValue"
        @update:model-value="$emit('update:modelValue', $event)"
        :placeholder="placeholder"
        class="path-input"
      />
      <el-button @click="openBrowser" class="browse-btn">浏览</el-button>
    </div>

    <!-- 文件浏览器对话框 -->
    <el-dialog 
      v-model="showBrowser" 
      :title="dialogTitle"
      width="70%"
    >
      <div class="file-browser">
        <!-- 顶部：盘符 -->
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

        <!-- 当前路径显示 -->
        <div class="current-path">
          <span>当前:</span>
          <span class="path-text">{{ currentPath }}</span>
        </div>

        <!-- 文件列表 -->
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

        <!-- 底部：上一级和路径输入 -->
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
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'

const props = defineProps<{
  modelValue: string
  placeholder?: string
  dialogTitle?: string
}>()

const emit = defineEmits(['update:modelValue'])

const showBrowser = ref(false)
const currentPath = ref('')
const selectedPath = ref('')
const fileItems = ref<any[]>([])
const drives = ref<any[]>([])
const inputPath = ref('')

// 默认盘符
const loadDrives = () => {
  drives.value = [
    { name: 'C盘', path: 'C:\\' },
    { name: 'D盘', path: 'D:\\' },
    { name: 'E盘', path: 'E:\\' },
    { name: 'F盘', path: 'F:\\' },
  ]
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
    inputPath.value = response.data.path
  } catch (error) {
    currentPath.value = path
    fileItems.value = []
    selectedPath.value = path
    inputPath.value = path
  }
}

// 打开浏览器
const openBrowser = () => {
  loadDrives()
  const storageKey = `last_path_${props.dialogTitle || 'default'}`
  const lastPath = localStorage.getItem(storageKey)
  const startPath = lastPath || props.modelValue || 'D:\\'
  showBrowser.value = true
  loadFiles(startPath)
}

// 导航
const navigateTo = (path: string) => {
  if (path) loadFiles(path)
}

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

// 粘贴路径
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

// 确认选择
const confirmSelection = () => {
  if (selectedPath.value) {
    emit('update:modelValue', selectedPath.value)
    // 保存路径
    const storageKey = `last_path_${props.dialogTitle || 'default'}`
    localStorage.setItem(storageKey, selectedPath.value)
  }
  showBrowser.value = false
}
</script>

<style scoped>
.path-browser {
  width: 100%;
}

.path-input-row {
  display: flex;
  gap: 8px;
}

.path-input {
  flex: 1;
}

.browse-btn {
  background: var(--bg-card) !important;
  border: 1px solid var(--border-color) !important;
  color: var(--text-primary) !important;
}

.browse-btn:hover {
  border-color: var(--primary-color) !important;
  color: var(--primary-color) !important;
}

/* 文件浏览器 */
.file-browser {
  background: var(--bg-input);
  border-radius: 8px;
  padding: 16px;
}

.browser-header {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}

.current-path {
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--bg-secondary);
  padding: 8px 12px;
  border-radius: 6px;
  margin-bottom: 12px;
}

.current-path span:first-child {
  color: var(--text-muted);
  white-space: nowrap;
}

.current-path .path-text {
  color: var(--text-primary);
  word-break: break-all;
}

.browser-footer {
  display: flex;
  gap: 8px;
  margin-top: 12px;
  align-items: center;
}

/* 表格样式 */
.file-browser :deep(.el-table) {
  --el-table-bg-color: var(--bg-card);
  --el-table-row-hover-bg-color: var(--bg-card-hover);
  --el-table-header-bg-color: var(--bg-secondary);
  --el-table-header-text-color: var(--primary-color);
  --el-table-text-color: var(--text-primary);
  --el-table-border-color: var(--border-color);
}

.file-browser :deep(.el-button) {
  background: var(--bg-card) !important;
  border: 1px solid var(--border-color) !important;
  color: var(--text-primary) !important;
}

.file-browser :deep(.el-button:hover) {
  border-color: var(--primary-color) !important;
  color: var(--primary-color) !important;
}

.file-browser :deep(.el-input__wrapper) {
  background: var(--bg-input) !important;
  border: 1px solid var(--border-color) !important;
}

.file-browser :deep(.el-input__inner) {
  color: var(--text-primary) !important;
}
</style>