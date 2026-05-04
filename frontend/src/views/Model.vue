<template>
  <div class="model-container">
    <h1 class="page-title">模型管理</h1>

    <el-card class="card">
      <template #header>
        <div class="card-header">
          <span>模型历史记录</span>
          <el-button type="primary" @click="openAddDialog">添加模型</el-button>
        </div>
      </template>

      <el-table :data="models" style="width: 100%">
        <el-table-column prop="model_name" label="模型名称" width="180" />
        <el-table-column prop="weight_name" label="权重名称" width="220" show-overflow-tooltip />
        <el-table-column prop="algorithm_path" label="模型根目录" show-overflow-tooltip />
        <el-table-column prop="weight_path" label="权重文件路径" show-overflow-tooltip />
        <el-table-column prop="source" label="来源" width="110" />
        <el-table-column prop="size_mb" label="大小(MB)" width="120" />
        <el-table-column prop="modified" label="修改时间" width="180" />
        <el-table-column label="操作" width="220">
          <template #default="{ row }">
            <el-button size="small" @click="selectModel(row)">选择</el-button>
            <el-button size="small" @click="openEditDialog(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteModel(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card v-if="selectedModel" class="card">
      <template #header>当前选中: {{ selectedModel.model_name || selectedModel.name }}</template>
      <div class="selected-info">
        <p><strong>模型名称:</strong> {{ selectedModel.model_name || selectedModel.name || '-' }}</p>
        <p><strong>权重名称:</strong> {{ selectedModel.weight_name || '-' }}</p>
        <p><strong>模型根目录:</strong> {{ selectedModel.algorithm_path || '-' }}</p>
        <p><strong>权重文件路径:</strong> {{ selectedModel.weight_path || '-' }}</p>
        <p><strong>数据集:</strong> {{ selectedModel.dataset || '-' }}</p>
        <p><strong>训练批次:</strong> {{ selectedModel.run || '-' }}</p>
        <p><strong>来源:</strong> {{ selectedModel.source || '-' }}</p>
        <p><strong>权重大小:</strong> {{ selectedModel.size_mb || 0 }} MB</p>
        <p><strong>修改时间:</strong> {{ selectedModel.modified || '-' }}</p>
      </div>
    </el-card>

    <el-dialog v-model="showDialog" :title="dialogMode === 'add' ? '添加模型' : '编辑模型'" width="55%">
      <el-form label-position="top">
        <el-alert
          title="同名模型不会覆盖，系统会自动按 模型名_V2 / V3... 生成历史版本。"
          type="info"
          :closable="false"
          class="version-tip"
        />
        <el-form-item label="模型名称">
          <el-input v-model="form.model_name" placeholder="例如: FIMP双流版" />
        </el-form-item>
        <el-form-item label="权重名称">
          <el-input v-model="form.weight_name" placeholder="例如: E70_s0.8951.pth" />
        </el-form-item>
        <el-form-item label="模型根目录">
          <PathSelector
            v-model="form.algorithm_path"
            placeholder="选择包含 train.py / test.py 的模型根目录"
            dialog-title="选择模型根目录"
            select-mode="directory"
            @update:model-value="handleAlgorithmPathChange"
          />
        </el-form-item>
        <el-form-item label="权重文件路径">
          <PathSelector
            v-model="form.weight_path"
            placeholder="选择 .pth 权重文件"
            dialog-title="选择模型权重文件"
            select-mode="file"
            :file-extensions="['.pth']"
            @update:model-value="handleWeightPathChange"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" @click="submitForm">{{ dialogMode === 'add' ? '确定' : '保存' }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import axios from 'axios'
import PathSelector from '../components/PathSelector.vue'

type ModelItem = {
  id?: string
  name?: string
  model_name?: string
  weight_name?: string
  algorithm_path?: string
  weight_path?: string
  dataset?: string
  run?: string
  size_mb?: number
  modified?: string
  source?: string
}

const DRAFT_KEY = 'model_page_draft'
const models = ref<ModelItem[]>([])
const selectedModel = ref<ModelItem | null>(null)
const showDialog = ref(false)
const dialogMode = ref<'add' | 'edit'>('add')
const editingId = ref('')
let restoringDraft = false

const form = reactive({
  model_name: '',
  weight_name: '',
  algorithm_path: '',
  weight_path: '',
})

const resetForm = () => {
  form.model_name = ''
  form.weight_name = ''
  form.algorithm_path = ''
  form.weight_path = ''
  editingId.value = ''
}

const persistDraft = () => {
  if (restoringDraft) return
  localStorage.setItem(
    DRAFT_KEY,
    JSON.stringify({
      selectedModel: selectedModel.value,
      showDialog: showDialog.value,
      dialogMode: dialogMode.value,
      editingId: editingId.value,
      form: { ...form },
    }),
  )
}

const restoreDraft = () => {
  const saved = localStorage.getItem(DRAFT_KEY)
  if (!saved) return
  try {
    restoringDraft = true
    const parsed = JSON.parse(saved)
    selectedModel.value = parsed.selectedModel || null
    showDialog.value = Boolean(parsed.showDialog)
    dialogMode.value = parsed.dialogMode || 'add'
    editingId.value = parsed.editingId || ''
    Object.assign(form, parsed.form || {})
  } finally {
    restoringDraft = false
  }
}

const loadModels = async () => {
  const response = await axios.get('/api/models')
  models.value = response.data
  if (selectedModel.value?.id) {
    selectedModel.value = models.value.find((item) => item.id === selectedModel.value?.id) || selectedModel.value
  }
}

const selectModel = (model: ModelItem) => {
  selectedModel.value = model
  localStorage.setItem('selected_model', JSON.stringify(model))
  persistDraft()
  ElMessage.success(`已选择模型: ${model.model_name || model.name}`)
}

const openAddDialog = () => {
  dialogMode.value = 'add'
  resetForm()
  showDialog.value = true
  persistDraft()
}

const openEditDialog = (model: ModelItem) => {
  dialogMode.value = 'edit'
  editingId.value = model.id || ''
  form.model_name = model.model_name || model.name || ''
  form.weight_name = model.weight_name || ''
  form.algorithm_path = model.algorithm_path || ''
  form.weight_path = model.weight_path || ''
  showDialog.value = true
  persistDraft()
}

const handleAlgorithmPathChange = (value: string) => {
  form.algorithm_path = value
  if (!form.model_name) {
    form.model_name = value.split('\\').filter(Boolean).pop() || ''
  }
  persistDraft()
}

const handleWeightPathChange = (value: string) => {
  form.weight_path = value
  if (!form.weight_name) {
    form.weight_name = value.split('\\').filter(Boolean).pop() || ''
  }
  persistDraft()
}

const submitForm = async () => {
  if (!form.model_name || !form.algorithm_path) {
    ElMessage.warning('请至少填写模型名称和模型根目录')
    return
  }

  const payload = {
    model_name: form.model_name,
    weight_name: form.weight_name,
    name: form.model_name,
    filename: form.weight_name,
    algorithm_path: form.algorithm_path,
    weight_path: form.weight_path,
  }

  if (dialogMode.value === 'add') {
    await axios.post('/api/models', payload)
    ElMessage.success('模型已添加')
  } else {
    if (!editingId.value) {
      ElMessage.error('当前模型记录缺少 id，请刷新页面后重试')
      return
    }
    const response = await axios.put(`/api/models/${editingId.value}`, payload)
    if (response.data?.status !== 'success') {
      ElMessage.error(response.data?.message || '模型更新失败')
      return
    }
    ElMessage.success('模型已更新')
  }

  showDialog.value = false
  resetForm()
  await loadModels()
  persistDraft()
}

const deleteModel = async (model: ModelItem) => {
  await ElMessageBox.confirm(`确认删除模型记录“${model.model_name || model.name}”吗？`, '删除确认', { type: 'warning' })
  await axios.delete(`/api/models/${model.id}`)
  if (selectedModel.value?.id === model.id) selectedModel.value = null
  await loadModels()
  persistDraft()
  ElMessage.success('模型记录已删除')
}

watch(
  () => ({ selectedModel: selectedModel.value, showDialog: showDialog.value, dialogMode: dialogMode.value, editingId: editingId.value, form: { ...form } }),
  () => persistDraft(),
  { deep: true },
)

onMounted(() => {
  restoreDraft()
  void loadModels()
})
</script>

<style scoped>
.model-container { padding: 0; }
.page-title { color: var(--primary-color); font-size: 24px; font-weight: 800; margin-bottom: 20px; }
.card { background: var(--bg-card) !important; border: 1px solid var(--border-color) !important; margin-bottom: 16px; }
.card :deep(.el-card__header) { color: var(--primary-color) !important; font-weight: 600; border-bottom: 1px solid var(--border-color) !important; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.selected-info p { color: var(--text-secondary); margin: 8px 0; }
.selected-info strong { color: var(--text-primary); }
.version-tip { margin-bottom: 16px; }
:deep(.el-table) { background: transparent !important; color: var(--text-primary) !important; border-color: var(--border-color) !important; }
:deep(.el-table::before) { background: var(--border-color) !important; }
:deep(.el-table__inner-wrapper), :deep(.el-table__header-wrapper), :deep(.el-table__body-wrapper), :deep(.el-table__border-left-patch), :deep(.el-table__body), :deep(.el-table__header) { background: #ffffff !important; }
:deep(.el-table th.el-table__cell) { background: #ffffff !important; color: var(--primary-color) !important; border-bottom: 1px solid var(--border-color) !important; }
:deep(.el-table td.el-table__cell) { background: #ffffff !important; color: var(--text-primary) !important; border-bottom: 1px solid var(--border-color) !important; }
:deep(.el-table__row), :deep(.el-table__body tr), :deep(.el-table__body tbody tr) { background: #ffffff !important; }
:deep(.el-table__body tr:hover > td.el-table__cell), :deep(.el-table__body tr.hover-row > td.el-table__cell), :deep(.el-table__body tr.current-row > td.el-table__cell), :deep(.el-table__body tbody tr:hover > td) { background: rgba(53, 99, 233, 0.08) !important; color: var(--text-primary) !important; }
:deep(.el-input__wrapper) { background: var(--bg-input) !important; border: 1px solid var(--border-color) !important; box-shadow: none !important; }
:deep(.el-input__inner) { color: var(--text-primary) !important; }
</style>
