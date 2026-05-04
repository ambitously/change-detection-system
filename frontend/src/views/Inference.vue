<template>
  <div class="inference-container">
    <h1 class="page-title">预测结果</h1>

    <div class="inference-content">
      <div class="config-panel">
        <el-card class="card">
          <template #header>
            <div class="card-header">
              <span>模型选择</span>
              <el-button class="help-button" circle plain @click="modelInfoVisible = true">?</el-button>
            </div>
          </template>
          <el-form label-position="top">
            <el-form-item label="从模型管理中选择">
              <el-select v-model="selectedModelName" placeholder="选择模型" @change="onModelChange">
                <el-option v-for="model in models" :key="model.model_name || model.name" :label="model.model_name || model.name" :value="model.model_name || model.name" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <template #label>
                <div class="label-with-help">
                  <span>推理权重文件</span>
                  <el-button class="help-button" circle plain @click="weightInfoVisible = true">?</el-button>
                </div>
              </template>
              <el-input :model-value="form.modelPath" readonly placeholder="从模型管理中自动读取" />
            </el-form-item>
          </el-form>
        </el-card>

        <el-card class="card">
          <template #header>推理配置</template>
          <el-form label-position="top">
            <el-form-item label="目标数据集">
              <el-select v-model="selectedDatasetName" placeholder="从数据管理中选择" @change="onDatasetChange">
                <el-option
                  v-for="ds in datasets"
                  :key="ds.name"
                  :label="`${ds.name} (训练:${ds.train_count || 0}, 测试:${ds.test_count || 0})`"
                  :value="ds.name"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="推理数据划分">
              <el-select v-model="form.split" @change="syncOutputName">
                <el-option label="train" value="train" />
                <el-option label="val" value="val" />
                <el-option label="test" value="test" />
                <el-option label="全集" value="full" />
              </el-select>
            </el-form-item>
            <el-form-item label="输出目录">
              <PathSelector
                v-model="form.outputPath"
                placeholder="默认是当前模型根目录下的 vis 文件夹"
                dialog-title="选择预测结果输出目录"
                select-mode="directory"
              />
            </el-form-item>
            <el-form-item label="输出子目录名">
              <el-input v-model="form.outputName" placeholder="默认按 模型名_predict 命名" />
            </el-form-item>
            <el-form-item label="批次大小">
              <el-input-number v-model="form.batchSize" :min="1" :max="16" />
            </el-form-item>
          </el-form>
        </el-card>

        <el-card class="card">
          <template #header>控制</template>
          <div class="control-buttons">
            <el-button type="primary" @click="startPrediction" :loading="isRunning">开始执行预测</el-button>
            <el-button type="danger" @click="stopPrediction" :disabled="!isRunning">停止</el-button>
            <el-button @click="clearRuntimeState" :disabled="isRunning">清除当前状态栏数据</el-button>
          </div>
          <div class="status-bar">
            <el-tag :type="statusType">{{ statusText }}</el-tag>
          </div>
          <el-progress v-if="isRunning || progress > 0" :percentage="progress" :status="progressStatus" />
        </el-card>
      </div>

      <div class="results-panel">
        <el-card class="card">
          <template #header>预测日志</template>
          <div class="progress-box">
            <div class="progress-box-title">当前进度</div>
            <div class="progress-box-text">{{ currentProgress }}</div>
          </div>
          <el-input v-model="logOutput" type="textarea" :rows="18" readonly class="log-textarea" />
        </el-card>

        <el-card class="card error-card">
          <template #header>错误信息</template>
          <el-input v-model="errorOutput" type="textarea" :rows="10" readonly class="error-textarea" />
        </el-card>

        <el-card class="card">
          <template #header>任务结果</template>
          <div class="task-result">
            <p>输出目录: {{ resultOutputPath || '-' }}</p>
            <p>输出子目录: {{ resultOutputName || '-' }}</p>
            <p>当前用途: 单权重推理到目标数据集</p>
          </div>
        </el-card>
      </div>
    </div>

    <el-dialog v-model="modelInfoVisible" title="模型说明" width="560px">
      <div class="info-dialog">
        <p><strong>模型根目录:</strong> {{ selectedModel?.algorithm_path || '-' }}</p>
        <p><strong>默认权重文件:</strong> {{ selectedModel?.weight_path || '-' }}</p>
      </div>
    </el-dialog>

    <el-dialog v-model="weightInfoVisible" title="推理权重说明" width="560px">
      <div class="info-dialog">
        <p><strong>推理权重文件:</strong> {{ form.modelPath || selectedModel?.weight_path || '-' }}</p>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'
import PathSelector from '../components/PathSelector.vue'

type ModelItem = { name?: string; model_name?: string; weight_name?: string; algorithm_path?: string; weight_path?: string }
type DatasetItem = { name: string; path: string; train_count?: number; test_count?: number }

const DRAFT_KEY = 'inference_page_draft'
const models = ref<ModelItem[]>([])
const datasets = ref<DatasetItem[]>([])
const selectedModelName = ref('')
const selectedDatasetName = ref('')
const modelInfoVisible = ref(false)
const weightInfoVisible = ref(false)
let restoringDraft = false

const selectedModel = computed(() => models.value.find((item) => (item.model_name || item.name) === selectedModelName.value))
const selectedDataset = computed(() => datasets.value.find((item) => item.name === selectedDatasetName.value))

const form = reactive({ modelPath: '', dataPath: '', split: 'test', outputPath: '', outputName: '', batchSize: 1 })
const isRunning = ref(false)
const progress = ref(0)
const currentProgress = ref('等待开始预测')
const logOutput = ref('预测日志将显示在这里...')
const errorOutput = ref('')
const resultOutputPath = ref('')
const resultOutputName = ref('')
const runningPid = ref<number | null>(null)
const logPath = ref('')
const errorPath = ref('')
let pollingTimer: number | null = null

const statusText = computed(() => (isRunning.value ? '执行中' : '待机'))
const statusType = computed(() => (isRunning.value ? 'success' : 'info'))
const progressStatus = computed(() => (isRunning.value ? '' : 'success'))

const persistDraft = () => {
  if (restoringDraft) return
  localStorage.setItem(DRAFT_KEY, JSON.stringify({
    selectedModelName: selectedModelName.value,
    selectedDatasetName: selectedDatasetName.value,
    form: { ...form },
    runtime: {
      isRunning: isRunning.value,
      progress: progress.value,
      currentProgress: currentProgress.value,
      logOutput: logOutput.value,
      errorOutput: errorOutput.value,
      resultOutputPath: resultOutputPath.value,
      resultOutputName: resultOutputName.value,
      runningPid: runningPid.value,
      logPath: logPath.value,
      errorPath: errorPath.value,
    },
  }))
}

const restoreDraft = () => {
  const saved = localStorage.getItem(DRAFT_KEY)
  if (!saved) return false
  try {
    restoringDraft = true
    const parsed = JSON.parse(saved)
    selectedModelName.value = parsed.selectedModelName || ''
    selectedDatasetName.value = parsed.selectedDatasetName || ''
    Object.assign(form, parsed.form || {})
    const runtime = parsed.runtime || {}
    isRunning.value = Boolean(runtime.isRunning)
    progress.value = runtime.progress || 0
    currentProgress.value = runtime.currentProgress || '等待开始预测'
    logOutput.value = runtime.logOutput || '预测日志将显示在这里...'
    errorOutput.value = runtime.errorOutput || ''
    resultOutputPath.value = runtime.resultOutputPath || ''
    resultOutputName.value = runtime.resultOutputName || ''
    runningPid.value = runtime.runningPid || null
    logPath.value = runtime.logPath || ''
    errorPath.value = runtime.errorPath || ''
    return true
  } catch {
    return false
  } finally {
    restoringDraft = false
  }
}

const clearRuntimeState = () => {
  if (isRunning.value) return
  progress.value = 0
  currentProgress.value = '等待开始预测'
  logOutput.value = '预测日志将显示在这里...'
  errorOutput.value = ''
  resultOutputPath.value = ''
  resultOutputName.value = ''
  runningPid.value = null
  logPath.value = ''
  errorPath.value = ''
  persistDraft()
}

const loadModels = async () => {
  const response = await axios.get('/api/models')
  models.value = response.data
  if (selectedModelName.value && selectedModel.value) return onModelChange()
  if (!selectedModelName.value && models.value.length > 0) {
    selectedModelName.value = models.value[0].model_name || models.value[0].name || ''
    onModelChange()
  }
}

const loadDatasets = async () => {
  const response = await axios.get('/api/datasets')
  datasets.value = response.data
  if (selectedDatasetName.value && selectedDataset.value) return onDatasetChange()
  if (!selectedDatasetName.value && datasets.value.length > 0) {
    selectedDatasetName.value = datasets.value[0].name
    onDatasetChange()
  }
}

const syncOutputName = () => {
  const modelName = selectedModel.value?.model_name || selectedModel.value?.name || ''
  if (modelName) form.outputName = `${modelName}_predict`
}

const onModelChange = () => {
  if (!selectedModel.value) return
  form.modelPath = selectedModel.value.weight_path || ''
  if (selectedModel.value.algorithm_path) form.outputPath = `${selectedModel.value.algorithm_path}\\vis`
  syncOutputName()
  persistDraft()
}

const onDatasetChange = () => {
  if (!selectedDataset.value) return
  form.dataPath = selectedDataset.value.path
  if (!form.outputName) syncOutputName()
  persistDraft()
}

const validateForm = () => {
  const errors: string[] = []
  if (!selectedModel.value?.algorithm_path) errors.push('请选择模型')
  if (!form.modelPath) errors.push('当前模型未配置权重文件')
  if (!form.dataPath) errors.push('请选择目标数据集')
  if (!form.outputPath) errors.push('请设置输出目录')
  return errors
}

const fetchPredictionLog = async () => {
  if (!logPath.value) return
  const logResponse = await axios.get('/api/logs/content', { params: { path: logPath.value, max_lines: 600 } })
  logOutput.value = logResponse.data.content || logOutput.value
  if (errorPath.value) {
    const errorResponse = await axios.get('/api/logs/content', { params: { path: errorPath.value, max_lines: 300 } })
    errorOutput.value = errorResponse.data.content || ''
  }
  if (runningPid.value) {
    const status = await axios.get('/api/test/status')
    const active = status.data.active || []
    const stillRunning = active.some((item: any) => item.pid === runningPid.value)
    if (!stillRunning) {
      isRunning.value = false
      progress.value = 100
      currentProgress.value = '预测已完成'
      runningPid.value = null
      stopPolling()
      logOutput.value += '\n预测任务已结束。'
      persistDraft()
    }
  }
}

const startPolling = () => {
  stopPolling()
  void fetchPredictionLog()
  pollingTimer = window.setInterval(() => { void fetchPredictionLog() }, 2000)
}

const stopPolling = () => {
  if (pollingTimer !== null) {
    window.clearInterval(pollingTimer)
    pollingTimer = null
  }
}

const restorePredictionStatus = async () => {
  const status = await axios.get('/api/test/status')
  const active = status.data.active || []
  if (!active.length) return
  const matched = runningPid.value
    ? active.find((item: any) => item.pid === runningPid.value) || active[active.length - 1]
    : active[active.length - 1]
  isRunning.value = true
  runningPid.value = matched.pid
  progress.value = Math.max(progress.value, 1)
  currentProgress.value = `运行中 | PID ${matched.pid}`
  if (!logOutput.value || logOutput.value === '预测日志将显示在这里...') {
    logOutput.value = `检测到正在运行的预测任务\nPID: ${matched.pid}\n工作目录:\n${matched.workdir}\n\n命令:\n${matched.command}\n`
  }
  startPolling()
}

const startPrediction = async () => {
  const errors = validateForm()
  if (errors.length > 0) {
    errorOutput.value = errors.join('\n')
    ElMessage.error('预测任务启动失败')
    return
  }

  try {
    isRunning.value = true
    progress.value = 1
    currentProgress.value = '正在启动预测...'
    errorOutput.value = ''
    logOutput.value = '正在提交预测任务...\n'
    const response = await axios.post('/api/test/start', {
      algorithm_path: selectedModel.value?.algorithm_path || '',
      dataset_name: selectedDatasetName.value,
      split: form.split,
      output_name: form.outputName,
      model_path: form.modelPath,
      data_path: form.dataPath,
      output_path: form.outputPath,
      batch_size: form.batchSize,
      fuse_block: 3,
    })
    if (response.data.status !== 'started') throw new Error(response.data.message || '预测任务启动失败')
    runningPid.value = response.data.pid
    logPath.value = response.data.log_path || ''
    errorPath.value = response.data.error_path || ''
    resultOutputPath.value = response.data.output_root || form.outputPath
    resultOutputName.value = response.data.output_name || form.outputName
    currentProgress.value = `运行中 | PID ${response.data.pid}`
    persistDraft()
    logOutput.value += `预测任务已启动\nPID: ${response.data.pid}\n命令:\n${response.data.command}\n`
    startPolling()
    ElMessage.success('预测任务已启动')
  } catch (error: any) {
    isRunning.value = false
    progress.value = 0
    currentProgress.value = '启动失败'
    runningPid.value = null
    stopPolling()
    errorOutput.value = error?.message || '预测任务启动失败'
    ElMessage.error('预测任务启动失败')
  }
}

const stopPrediction = async () => {
  try {
    const response = await axios.post('/api/test/stop', { pid: runningPid.value })
    if (response.data.status !== 'stopped' && response.data.status !== 'idle') throw new Error(response.data.message || '停止预测任务失败')
    isRunning.value = false
    progress.value = 0
    currentProgress.value = '已停止'
    runningPid.value = null
    stopPolling()
    logOutput.value += `\n${response.data.message}\n`
    persistDraft()
    ElMessage.success(response.data.message)
  } catch (error: any) {
    errorOutput.value = error?.message || '停止预测任务失败'
    ElMessage.error('停止预测任务失败')
  }
}

watch(() => ({ selectedModelName: selectedModelName.value, selectedDatasetName: selectedDatasetName.value, form: { ...form }, runtime: { isRunning: isRunning.value, progress: progress.value, currentProgress: currentProgress.value, logOutput: logOutput.value, errorOutput: errorOutput.value, resultOutputPath: resultOutputPath.value, resultOutputName: resultOutputName.value, runningPid: runningPid.value, logPath: logPath.value, errorPath: errorPath.value } }), () => persistDraft(), { deep: true })

onMounted(async () => {
  try {
    restoreDraft()
    await loadModels()
    await loadDatasets()
    await restorePredictionStatus()
  } catch (error) {
    console.error(error)
    ElMessage.error('加载模型或数据集失败')
  }
})

onUnmounted(() => {
  stopPolling()
})
</script>

<style scoped>
.inference-container { padding: 0; }
.page-title { color: var(--primary-color); font-size: 24px; font-weight: 800; margin-bottom: 20px; }
.inference-content { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.config-panel, .results-panel { display: flex; flex-direction: column; gap: 16px; }
.card { background: var(--bg-card) !important; border: 1px solid var(--border-color) !important; }
.card :deep(.el-card__header) { color: var(--primary-color) !important; font-weight: 600; border-bottom: 1px solid var(--border-color) !important; }
.card-header, .label-with-help { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.help-button { width: 22px; height: 22px; min-height: 22px; padding: 0; font-weight: 700; }
.control-buttons { display: flex; flex-wrap: wrap; gap: 12px; }
.task-result p { color: var(--text-secondary); margin: 8px 0 0; }
.info-dialog p { margin: 0 0 12px; line-height: 1.7; word-break: break-all; }
.status-bar { margin-top: 16px; }
.progress-box { margin-bottom: 14px; padding: 12px 14px; border: 1px solid var(--border-color); border-radius: 12px; background: rgba(53, 99, 233, 0.06); }
.progress-box-title { color: var(--primary-color); font-size: 13px; font-weight: 700; margin-bottom: 6px; }
.progress-box-text { color: var(--text-secondary); font-family: Consolas, Monaco, monospace; word-break: break-all; }
.log-textarea :deep(.el-textarea__inner), .error-textarea :deep(.el-textarea__inner) { background: var(--bg-input) !important; color: var(--text-primary) !important; border: 1px solid var(--border-color) !important; font-family: 'Consolas', monospace; font-size: 12px; min-height: 220px; overflow-y: auto !important; resize: vertical; }
@media (max-width: 1200px) { .inference-content { grid-template-columns: 1fr; } }
</style>
