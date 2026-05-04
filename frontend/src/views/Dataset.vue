<template>
  <div class="dataset-container">
    <h1 class="page-title">数据管理</h1>

    <el-tabs v-model="activeTab" class="dataset-tabs">
      <el-tab-pane label="数据集选择" name="datasets">
        <el-card class="card">
          <template #header>
            <div class="card-header">
              <span>数据集列表</span>
              <el-button type="primary" @click="showAddDialog = true">添加数据集</el-button>
            </div>
          </template>

          <el-table :data="datasets" style="width: 100%">
            <el-table-column prop="name" label="名称" width="180" />
            <el-table-column prop="path" label="路径" show-overflow-tooltip />
            <el-table-column prop="train_count" label="训练样本" width="110" />
            <el-table-column prop="test_count" label="测试样本" width="110" />
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag :type="row.exists ? 'success' : 'danger'">{{ row.exists ? '存在' : '缺失' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="210">
              <template #default="{ row }">
                <el-button size="small" @click="selectDataset(row)">选择</el-button>
                <el-button size="small" @click="openEditDialog(row)">编辑</el-button>
                <el-button size="small" type="danger" @click="deleteDataset(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>

        <el-card class="card" v-if="selectedDataset">
          <template #header>当前选中: {{ selectedDataset.name }}</template>
          <div class="selected-info">
            <p><strong>路径:</strong> {{ selectedDataset.path }}</p>
            <p><strong>训练样本:</strong> {{ selectedDataset.train_count }}</p>
            <p><strong>测试样本:</strong> {{ selectedDataset.test_count }}</p>
          </div>
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="数据预处理" name="preprocess">
        <el-card class="card">
          <template #header>数据预处理</template>
          <el-form label-position="top">
            <el-form-item label="选择数据集">
              <el-select v-model="preprocessDataset" placeholder="选择要预处理的数据集">
                <el-option v-for="ds in datasets" :key="ds.name" :label="ds.name" :value="ds.name" />
              </el-select>
            </el-form-item>
            <el-form-item label="操作类型">
              <el-radio-group v-model="preprocessType">
                <el-radio label="resize">调整尺寸</el-radio>
                <el-radio label="augment">数据增强</el-radio>
                <el-radio label="split">数据划分</el-radio>
              </el-radio-group>
            </el-form-item>
            <el-button type="primary" @click="runPreprocess">执行预处理</el-button>
          </el-form>
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="训练记录" name="records">
        <el-card class="card">
          <template #header>
            <div class="card-header">
              <span>训练记录</span>
              <el-button @click="loadRecords">刷新</el-button>
            </div>
          </template>

          <el-table :data="records" style="width: 100%">
            <el-table-column prop="name" label="名称" width="200" />
            <el-table-column prop="dataset" label="数据集" width="150" />
            <el-table-column prop="created" label="创建时间" width="180" />
            <el-table-column prop="path" label="路径" show-overflow-tooltip />
            <el-table-column label="操作" width="120">
              <template #default="{ row }">
                <el-button size="small" @click="loadRecord(row)">加载</el-button>
                <el-button size="small" @click="openFolder(row)">打开</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="showAddDialog" title="添加数据集" width="50%">
      <el-form label-position="top">
        <el-form-item label="数据集名称">
          <el-input v-model="newDataset.name" placeholder="例如: demo_dataset" />
        </el-form-item>
        <el-form-item label="数据集路径">
          <PathSelector v-model="newDataset.path" placeholder="选择数据集目录" dialog-title="选择数据集路径" @update:model-value="handleNewDatasetPathChange" />
          <div class="path-hint">目录应包含 A / B / label / list 等子目录</div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="addDataset">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showEditDialog" title="编辑数据集" width="50%">
      <el-form label-position="top">
        <el-form-item label="数据集名称">
          <el-input v-model="editDataset.name" placeholder="例如: demo_dataset" />
        </el-form-item>
        <el-form-item label="数据集路径">
          <PathSelector v-model="editDataset.path" placeholder="选择数据集目录" dialog-title="选择数据集路径" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" @click="updateDataset">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'
import PathSelector from '../components/PathSelector.vue'

type DatasetItem = { name: string; path: string; train_count?: number; test_count?: number; exists?: boolean }
type TrainRecord = { name: string; dataset: string; created: string; path: string }

const activeTab = ref('datasets')
const datasets = ref<DatasetItem[]>([])
const records = ref<TrainRecord[]>([])
const selectedDataset = ref<DatasetItem | null>(null)
const showAddDialog = ref(false)
const showEditDialog = ref(false)
const editingDatasetName = ref('')
const newDataset = reactive({ name: '', path: '' })
const editDataset = reactive({ name: '', path: '' })
const preprocessDataset = ref('')
const preprocessType = ref('resize')

const loadDatasets = async () => {
  try {
    const response = await axios.get('/api/datasets')
    datasets.value = response.data
  } catch (error) {
    console.error('加载数据集失败:', error)
  }
}

const loadRecords = async () => {
  try {
    const response = await axios.get('/api/train/records')
    records.value = response.data
  } catch (error) {
    console.error('加载训练记录失败:', error)
  }
}

const selectDataset = (dataset: DatasetItem) => {
  selectedDataset.value = dataset
  localStorage.setItem('selected_dataset', JSON.stringify(dataset))
  ElMessage.success(`已选择数据集: ${dataset.name}`)
}

const openEditDialog = (dataset: DatasetItem) => {
  editingDatasetName.value = dataset.name
  editDataset.name = dataset.name
  editDataset.path = dataset.path
  showEditDialog.value = true
}

const deleteDataset = async (dataset: DatasetItem) => {
  try {
    await axios.delete(`/api/datasets/${dataset.name}`)
    await loadDatasets()
    ElMessage.success('已删除数据集')
  } catch {
    ElMessage.error('删除失败')
  }
}

const handleNewDatasetPathChange = (value: string) => {
  newDataset.path = value
  if (!newDataset.name) newDataset.name = value.split('\\').filter(Boolean).pop() || ''
}

const addDataset = async () => {
  if (!newDataset.name || !newDataset.path) {
    ElMessage.warning('请填写完整信息')
    return
  }
  try {
    await axios.post('/api/datasets', { ...newDataset })
    showAddDialog.value = false
    newDataset.name = ''
    newDataset.path = ''
    await loadDatasets()
    ElMessage.success('添加成功')
  } catch {
    ElMessage.error('添加失败')
  }
}

const updateDataset = async () => {
  if (!editDataset.name || !editDataset.path) {
    ElMessage.warning('请填写完整信息')
    return
  }
  try {
    const response = await axios.put(`/api/datasets/${editingDatasetName.value}`, { ...editDataset })
    if (response.data?.status !== 'success') {
      ElMessage.error(response.data?.message || '更新失败')
      return
    }
    showEditDialog.value = false
    await loadDatasets()
    ElMessage.success('数据集已更新')
  } catch {
    ElMessage.error('更新失败')
  }
}

const runPreprocess = () => {
  ElMessage.info('预处理功能开发中...')
}

const loadRecord = (record: TrainRecord) => {
  ElMessage.info(`加载配置: ${record.name}`)
}

const openFolder = (record: TrainRecord) => {
  ElMessage.info(`打开文件夹: ${record.path}`)
}

onMounted(() => {
  void loadDatasets()
  void loadRecords()
})
</script>

<style scoped>
.dataset-container { padding: 0; }
.page-title { color: var(--primary-color); font-size: 24px; font-weight: 800; margin-bottom: 20px; }
.dataset-tabs :deep(.el-tabs__item) { color: var(--text-muted); }
.dataset-tabs :deep(.el-tabs__item.is-active) { color: var(--primary-color); }
.card { background: var(--bg-card) !important; border: 1px solid var(--border-color) !important; margin-bottom: 16px; }
.card :deep(.el-card__header) { color: var(--primary-color) !important; font-weight: 600; border-bottom: 1px solid var(--border-color) !important; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.selected-info p { color: var(--text-secondary); margin: 8px 0; }
.selected-info strong { color: var(--text-primary); }
.path-hint { color: var(--text-muted); font-size: 12px; margin-top: 4px; }
:deep(.el-table) { background: transparent !important; color: var(--text-primary) !important; border-color: var(--border-color) !important; }
:deep(.el-table::before) { background: var(--border-color) !important; }
:deep(.el-table__inner-wrapper), :deep(.el-table__header-wrapper), :deep(.el-table__body-wrapper), :deep(.el-table__border-left-patch), :deep(.el-table__body), :deep(.el-table__header) { background: #ffffff !important; }
:deep(.el-table th.el-table__cell) { background: #ffffff !important; color: var(--primary-color) !important; border-bottom: 1px solid var(--border-color) !important; }
:deep(.el-table td.el-table__cell) { background: #ffffff !important; color: var(--text-primary) !important; border-bottom: 1px solid var(--border-color) !important; }
:deep(.el-table__row), :deep(.el-table__body tr), :deep(.el-table__body tbody tr) { background: #ffffff !important; }
:deep(.el-table__body tr:hover > td.el-table__cell), :deep(.el-table__body tr.hover-row > td.el-table__cell), :deep(.el-table__body tr.current-row > td.el-table__cell), :deep(.el-table__body tbody tr:hover > td) { background: rgba(53, 99, 233, 0.08) !important; color: var(--text-primary) !important; }
:deep(.el-input__wrapper) { background: var(--bg-input) !important; border: 1px solid var(--border-color) !important; box-shadow: none !important; }
:deep(.el-input__inner) { color: var(--text-primary) !important; }
:deep(.el-select__wrapper) { background: var(--bg-input) !important; border: 1px solid var(--border-color) !important; }
</style>
