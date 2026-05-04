<template>
  <div class="path-selector">
    <el-input
      :model-value="modelValue"
      @update:model-value="emit('update:modelValue', $event)"
      :placeholder="placeholder"
      readonly
    >
      <template #append>
        <el-button @click="openBrowser">选择</el-button>
      </template>
    </el-input>

    <el-dialog
      v-model="showBrowser"
      :title="dialogTitle || '选择路径'"
      width="70%"
      append-to-body
      destroy-on-close
      :close-on-click-modal="false"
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

        <el-table :data="fileItems" @row-dblclick="handleDoubleClick" height="350">
          <el-table-column width="56">
            <template #default="{ row }">
              {{ row.is_dir ? '📁' : '📄' }}
            </template>
          </el-table-column>
          <el-table-column prop="name" label="名称" />
          <el-table-column label="操作" width="88">
            <template #default="{ row }">
              <el-button size="small" @click="selectItem(row)" :disabled="!canSelect(row)">
                选择
              </el-button>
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
        <span class="selection-hint">{{ selectionHint }}</span>
        <el-button @click="showBrowser = false">取消</el-button>
        <el-button type="primary" @click="confirmSelection">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'

type FileItem = {
  name: string
  path: string
  is_dir: boolean
  ext?: string
}

const props = withDefaults(
  defineProps<{
    modelValue: string
    placeholder?: string
    dialogTitle?: string
    selectMode?: 'file' | 'directory' | 'any'
    fileExtensions?: string[]
  }>(),
  {
    placeholder: '',
    dialogTitle: '',
    selectMode: 'any',
    fileExtensions: () => [],
  },
)

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const showBrowser = ref(false)
const currentPath = ref('')
const selectedPath = ref('')
const fileItems = ref<FileItem[]>([])
const drives = ref<{ name: string; path: string }[]>([])
const inputPath = ref('')

const normalizedExtensions = computed(() =>
  props.fileExtensions.map((ext) => ext.toLowerCase()),
)

const selectionHint = computed(() => {
  if (props.selectMode === 'directory') return '当前仅可选择文件夹'
  if (props.selectMode === 'file' && normalizedExtensions.value.length > 0) {
    return `当前仅可选择 ${normalizedExtensions.value.join(', ')} 文件`
  }
  if (props.selectMode === 'file') return '当前仅可选择文件'
  return '可选择文件或文件夹'
})

const loadDrives = () => {
  drives.value = [
    { name: 'C盘', path: 'C:\\' },
    { name: 'D盘', path: 'D:\\' },
    { name: 'E盘', path: 'E:\\' },
    { name: 'F盘', path: 'F:\\' },
  ]
}

const canSelect = (item: FileItem) => {
  if (props.selectMode === 'directory') return item.is_dir
  if (props.selectMode === 'file') {
    if (item.is_dir) return false
    if (normalizedExtensions.value.length === 0) return true
    return normalizedExtensions.value.includes((item.ext || '').toLowerCase())
  }
  return true
}

const loadFiles = async (path: string) => {
  try {
    const response = await axios.get('/api/filesystem/browse', {
      params: { path },
    })

    currentPath.value = response.data.path
    fileItems.value = response.data.items || []
    selectedPath.value = response.data.path
    inputPath.value = response.data.path
  } catch {
    currentPath.value = path
    fileItems.value = []
    selectedPath.value = path
    inputPath.value = path
  }
}

const openBrowser = () => {
  loadDrives()
  const storageKey = `last_path_${props.dialogTitle || 'default'}`
  const lastPath = localStorage.getItem(storageKey)
  const startPath = lastPath || props.modelValue || 'D:\\'
  showBrowser.value = true
  void loadFiles(startPath)
}

const navigateTo = (path: string) => {
  const target = path.trim()
  if (target) {
    void loadFiles(target)
  }
}

const navigateUp = () => {
  if (!currentPath.value) return

  const normalized = currentPath.value.replace(/[\\\/]+$/, '')
  const parent = normalized.replace(/[^\\]+$/, '')
  if (parent && parent !== currentPath.value) {
    void loadFiles(parent)
  }
}

const handleDoubleClick = (row: FileItem) => {
  if (row.is_dir) {
    void loadFiles(row.path)
    return
  }

  if (canSelect(row)) {
    selectItem(row)
    confirmSelection()
  }
}

const selectItem = (item: FileItem) => {
  if (!canSelect(item)) {
    ElMessage.warning(selectionHint.value)
    return
  }
  selectedPath.value = item.path
}

const pasteInputPath = async () => {
  try {
    const text = await navigator.clipboard.readText()
    if (!text) return

    inputPath.value = text.trim()
    void loadFiles(inputPath.value)
    ElMessage.success('已粘贴并跳转')
  } catch {
    ElMessage.warning('无法读取剪贴板')
  }
}

const confirmSelection = () => {
  if (!selectedPath.value) {
    showBrowser.value = false
    return
  }

  const matched = fileItems.value.find((item) => item.path === selectedPath.value)
  if (matched && !canSelect(matched)) {
    ElMessage.warning(selectionHint.value)
    return
  }

  emit('update:modelValue', selectedPath.value)
  const storageKey = `last_path_${props.dialogTitle || 'default'}`
  localStorage.setItem(storageKey, selectedPath.value)
  showBrowser.value = false
}
</script>

<style scoped>
.path-selector {
  width: 100%;
}

.path-selector :deep(.el-input__wrapper) {
  background: var(--bg-input) !important;
  border: 1px solid var(--border-color) !important;
}

.path-selector :deep(.el-input__inner) {
  color: var(--text-primary) !important;
}

.path-selector :deep(.el-input-group__append) {
  background: var(--bg-card) !important;
  border: 1px solid var(--border-color) !important;
}

.path-selector :deep(.el-input-group__append .el-button) {
  color: var(--text-primary) !important;
}

.path-selector :deep(.el-input-group__append .el-button:hover) {
  color: var(--primary-color) !important;
}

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

.path-text {
  color: var(--text-primary);
  word-break: break-all;
}

.browser-footer {
  display: flex;
  gap: 8px;
  margin-top: 12px;
  align-items: center;
}

.selection-hint {
  margin-right: auto;
  color: var(--text-muted);
  font-size: 12px;
}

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
  border-bottom-color: var(--border-color) !important;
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
  box-shadow: none !important;
}

.file-browser :deep(.el-input__inner) {
  color: var(--text-primary) !important;
}
</style>
