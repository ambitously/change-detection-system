<template>
  <div class="train-container">
    <h1 class="page-title">训练配置</h1>

    <div class="train-content">
      <div class="config-panel">
        <el-card class="config-card">
          <template #header>
            <div class="card-header">
              <span>模型选择</span>
              <el-button class="help-button" circle plain @click="modelInfoVisible = true">?</el-button>
            </div>
          </template>
          <el-form label-position="top">
            <el-form-item label="从模型管理中选择">
              <el-select v-model="selectedModelName" placeholder="优先从模型管理中选择" @change="onModelChange">
                <el-option
                  v-for="model in models"
                  :key="model.model_name || model.name"
                  :label="model.model_name || model.name"
                  :value="model.model_name || model.name"
                />
              </el-select>
            </el-form-item>
            <el-form-item>
              <template #label>
                <div class="label-with-help">
                  <span>Python 环境</span>
                  <el-button class="help-button" circle plain @click="pythonInfoVisible = true">?</el-button>
                </div>
              </template>
              <el-select v-model="pythonEnvName" disabled>
                <el-option v-for="env in pythonEnvOptions" :key="env.value" :label="env.label" :value="env.value" />
              </el-select>
            </el-form-item>
          </el-form>
        </el-card>

        <el-card class="config-card">
          <template #header>
            <div class="card-header">
              <span>数据集选择</span>
              <el-button class="help-button" circle plain @click="datasetInfoVisible = true">?</el-button>
            </div>
          </template>
          <el-form label-position="top">
            <el-form-item label="从数据管理中选择">
              <el-select v-model="selectedDatasetName" placeholder="优先从数据管理中选择" @change="onDatasetChange">
                <el-option
                  v-for="ds in datasets"
                  :key="ds.name"
                  :label="`${ds.name} (训练:${ds.train_count || 0}, 测试:${ds.test_count || 0})`"
                  :value="ds.name"
                />
              </el-select>
            </el-form-item>
          </el-form>
        </el-card>

        <el-card class="config-card">
          <template #header>记录训练日志</template>
          <el-form label-position="top">
            <el-form-item label="是否开启">
              <el-switch v-model="recordTrainLogEnabled" />
            </el-form-item>
            <el-form-item label="本轮 run 目录">
              <el-input :model-value="trainRunDirPreview" readonly />
            </el-form-item>
          </el-form>
        </el-card>

        <el-card class="config-card">
          <template #header>训练参数</template>
          <el-form label-position="top">
            <el-row :gutter="16">
              <el-col :span="12">
                <el-form-item label="本轮命名">
                  <el-input v-model="config.dataName" placeholder="传给 train.py 的 --dataname" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="训练轮数">
                  <el-input-number v-model="config.epochs" :min="1" :max="1000" :step="10" />
                </el-form-item>
              </el-col>
            </el-row>
            <el-row :gutter="16">
              <el-col :span="12">
                <el-form-item label="train_batchsize">
                  <el-input-number v-model="config.batchSize" :min="1" :max="128" :step="1" @change="syncValBatchSize" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="val_batchsize">
                  <el-input-number v-model="config.valBatchSize" :min="1" :max="128" :step="1" />
                </el-form-item>
              </el-col>
            </el-row>
            <el-row :gutter="16">
              <el-col :span="12">
                <el-form-item label="学习率">
                  <el-input-number v-model="config.lr" :min="0.000001" :max="1" :step="0.0001" :precision="6" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="num_workers">
                  <el-input-number v-model="config.numWorkers" :min="0" :max="16" :step="1" />
                </el-form-item>
              </el-col>
            </el-row>
            <el-row :gutter="16">
              <el-col :span="12">
                <el-form-item label="图片宽度">
                  <el-input-number v-model="config.imgWidth" :min="64" :max="2048" :step="32" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="图片高度">
                  <el-input-number v-model="config.imgHeight" :min="64" :max="2048" :step="32" />
                </el-form-item>
              </el-col>
            </el-row>
          </el-form>
        </el-card>

        <el-card class="config-card">
          <template #header>控制</template>
          <div class="control-buttons">
            <el-button type="primary" @click="startTraining" :loading="isTraining">开始训练</el-button>
            <el-button type="danger" @click="stopTraining" :disabled="!isTraining">停止</el-button>
            <el-button @click="saveCurrentConfig">保存配置</el-button>
            <el-button @click="loadSavedConfig">加载配置</el-button>
          </div>
          <div class="status-bar">
            <el-tag :type="statusType">{{ statusText }}</el-tag>
            <span v-if="deviceText" class="device-text">{{ deviceText }}</span>
          </div>
          <el-progress v-if="isTraining || progress > 0" :percentage="progress" :status="progressStatus" />
          <div v-if="currentProgressLine" class="progress-line">{{ currentProgressLine }}</div>
        </el-card>
      </div>

      <div class="monitor-panel">
        <el-card class="monitor-card">
          <template #header>样本预览</template>
          <div class="sample-grid">
            <div class="sample-row">
              <div class="sample-header">第一时相</div>
              <div class="sample-header">第二时相</div>
              <div class="sample-header">真值图</div>
              <div class="sample-header">预测图</div>
            </div>
            <div v-for="row in 2" :key="row" class="sample-row">
              <div v-for="col in 4" :key="col" class="sample-cell">等待样本</div>
            </div>
          </div>
        </el-card>

        <el-card class="monitor-card log-card">
          <template #header>训练日志</template>
          <div class="terminal-progress">
            <div class="terminal-progress-label">当前进度</div>
            <div class="terminal-progress-value">{{ currentProgressLine || (isTraining ? '等待进度输出...' : '未开始训练') }}</div>
          </div>
          <el-input v-model="logOutput" type="textarea" :rows="20" readonly class="log-textarea" />
        </el-card>

        <el-card class="monitor-card error-card">
          <template #header>错误信息</template>
          <el-input v-model="errorOutput" type="textarea" :rows="10" readonly class="error-textarea" />
        </el-card>
      </div>
    </div>

    <el-dialog v-model="modelInfoVisible" title="模型说明" width="560px">
      <div class="info-dialog">
        <p><strong>模型代码目录:</strong> {{ selectedModel?.algorithm_path || '-' }}</p>
        <p><strong>默认权重文件:</strong> {{ selectedModel?.weight_path || '-' }}</p>
      </div>
    </el-dialog>

    <el-dialog v-model="pythonInfoVisible" title="Python 环境说明" width="560px">
      <div class="info-dialog">
        <p><strong>当前运行解释器:</strong> {{ runtimePythonPath }}</p>
        <p>当前仍固定使用 DL 环境运行训练与测试。</p>
      </div>
    </el-dialog>

    <el-dialog v-model="datasetInfoVisible" title="数据集说明" width="560px">
      <div class="info-dialog">
        <p><strong>数据集路径:</strong> {{ selectedDataset?.path || '-' }}</p>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import axios from 'axios'

type DatasetItem = { name: string; path: string; train_count?: number; test_count?: number }
type ModelItem = { name?: string; model_name?: string; algorithm_path?: string; weight_path?: string }

const TRAIN_DRAFT_KEY = 'train_config_draft'

const datasets = ref<DatasetItem[]>([])
const models = ref<ModelItem[]>([])
const selectedDatasetName = ref('')
const selectedModelName = ref('')
const selectedDataset = computed(() => datasets.value.find((item) => item.name === selectedDatasetName.value))
const selectedModel = computed(() => models.value.find((item) => (item.model_name || item.name) === selectedModelName.value))

const pythonEnvName = ref('DL')
const runtimePythonPath = ref('D:\\Code\\Anaconda3\\envs\\DL\\python.exe')
const pythonEnvOptions = [{ label: 'DL (3.9.20)', value: 'DL' }]
const recordTrainLogEnabled = ref(true)

const modelInfoVisible = ref(false)
const pythonInfoVisible = ref(false)
const datasetInfoVisible = ref(false)

const config = reactive({
  algorithm: '',
  algorithmPath: '',
  datasetName: '',
  dataName: '',
  dataPath: '',
  logPath: '',
  epochs: 200,
  batchSize: 16,
  valBatchSize: 8,
  lr: 0.001,
  numWorkers: 0,
  imgWidth: 256,
  imgHeight: 256,
})

const isTraining = ref(false)
const progress = ref(0)
const logOutput = ref('训练日志将显示在这里...')
const errorOutput = ref('')
const currentProgressLine = ref('')
const deviceText = ref('')
const trainingPid = ref<number | null>(null)
const trainLogPath = ref('')
const trainErrorPath = ref('')
let logTimer: number | null = null
let restoringDraft = false

const statusText = computed(() => (isTraining.value ? '训练中' : '待机'))
const statusType = computed(() => (isTraining.value ? 'success' : 'info'))
const progressStatus = computed(() => (isTraining.value ? '' : 'success'))
const trainRunDirPreview = computed(() => {
  if (!config.logPath || !config.datasetName) return '选择模型和数据集后将自动生成本轮 run 目录'
  return `${config.logPath}\\${config.datasetName}\\run_xxxx`
})

const syncValBatchSize = () => {
  config.valBatchSize = Math.max(1, Math.floor(config.batchSize / 2))
}

const persistDraft = () => {
  if (restoringDraft) return
  localStorage.setItem(
    TRAIN_DRAFT_KEY,
    JSON.stringify({
      selectedModelName: selectedModelName.value,
      selectedDatasetName: selectedDatasetName.value,
      pythonEnvName: pythonEnvName.value,
      recordTrainLogEnabled: recordTrainLogEnabled.value,
      config: { ...config },
    }),
  )
}

const restoreDraft = () => {
  const saved = localStorage.getItem(TRAIN_DRAFT_KEY)
  if (!saved) return false
  try {
    restoringDraft = true
    const parsed = JSON.parse(saved)
    Object.assign(config, parsed.config || {})
    selectedModelName.value = parsed.selectedModelName || config.algorithm || ''
    selectedDatasetName.value = parsed.selectedDatasetName || config.datasetName || ''
    pythonEnvName.value = parsed.pythonEnvName || 'DL'
    recordTrainLogEnabled.value = parsed.recordTrainLogEnabled ?? true
    return true
  } catch {
    return false
  } finally {
    restoringDraft = false
  }
}

const tqdmLineRe = /^\s*\d{1,3}%\|.*\|\s+\d+\/\d+\s+\[.*$/
const sanitizeTrainLog = (content: string) => content.split(/[\r\n]+/).filter((line) => !tqdmLineRe.test(line)).join('\n').trim()

const formatProgressLine = (line: string) => {
  const match = line.match(/(\d{1,3})%\|.*\|\s+(\d+)\/(\d+)\s+\[(.+)\]/)
  if (!match) return line
  const [, percent, currentStep, totalStep, detail] = match
  return `${percent}% | ${currentStep}/${totalStep} [${detail}]`
}

const updateProgressFromLog = (content: string) => {
  const epochMatches = [...content.matchAll(/Epoch\s+(\d+)/g)]
  const progressLines = content
    .split(/[\r\n]+/)
    .map((line) => line.trim())
    .filter((line) => tqdmLineRe.test(line))
  const deviceMatch = content.match(/Current Device:\s*(.+)/)
  if (deviceMatch) deviceText.value = `当前设备: ${deviceMatch[1].trim()}`

  if (progressLines.length > 0) currentProgressLine.value = formatProgressLine(progressLines[progressLines.length - 1])
  else if (epochMatches.length > 0) currentProgressLine.value = `Epoch ${Number(epochMatches[epochMatches.length - 1][1]) + 1}/${config.epochs}`

  if (!epochMatches.length || config.epochs <= 0) return
  const currentEpoch = Number(epochMatches[epochMatches.length - 1][1])
  let batchRatio = 0
  if (progressLines.length > 0) {
    const latest = progressLines[progressLines.length - 1].match(/(\d{1,3})%\|.*\|\s+(\d+)\/(\d+)\s+\[/)
    const currentStep = Number(latest?.[2] || 0)
    const totalStep = Number(latest?.[3] || 0)
    if (totalStep > 0) batchRatio = Math.min(1, currentStep / totalStep)
  }
  progress.value = Math.min(99, Math.max(progress.value, Math.round(((currentEpoch + batchRatio) / config.epochs) * 100)))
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

const loadModels = async () => {
  const response = await axios.get('/api/models')
  models.value = response.data
  if (selectedModelName.value && selectedModel.value) return onModelChange()
  if (!selectedModelName.value && models.value.length > 0) {
    selectedModelName.value = models.value[0].model_name || models.value[0].name || ''
    onModelChange()
  }
}

const onDatasetChange = () => {
  if (!selectedDataset.value) return
  config.datasetName = selectedDataset.value.name
  config.dataName = config.dataName || selectedDataset.value.name
  config.dataPath = selectedDataset.value.path
  persistDraft()
}

const onModelChange = () => {
  if (!selectedModel.value) return
  config.algorithm = selectedModel.value.model_name || selectedModel.value.name || ''
  config.algorithmPath = selectedModel.value.algorithm_path || ''
  config.logPath = config.algorithmPath ? `${config.algorithmPath}\\logs` : ''
  persistDraft()
}

const validateTrainingConfig = () => {
  const errors: string[] = []
  if (!config.algorithmPath) errors.push('请先从模型管理中选择模型')
  if (!config.dataPath) errors.push('请先从数据管理中选择数据集')
  if (!config.logPath) errors.push('当前模型缺少日志根目录')
  if (!config.dataName) errors.push('请填写本轮命名')
  return errors
}

const startTraining = async () => {
  const errors = validateTrainingConfig()
  if (errors.length > 0) {
    errorOutput.value = errors.join('\n')
    ElMessage.error('训练启动失败，请检查配置')
    return
  }

  try {
    errorOutput.value = ''
    logOutput.value = recordTrainLogEnabled.value ? '正在提交训练任务...\n' : '训练任务已提交，日志记录开关当前关闭。\n'
    currentProgressLine.value = ''
    deviceText.value = ''
    isTraining.value = true
    progress.value = 0

    const response = await axios.post('/api/train/start', {
      algorithm: config.algorithm || selectedModelName.value,
      algorithm_path: config.algorithmPath,
      dataset_name: config.datasetName || selectedDatasetName.value,
      data_name: config.dataName,
      data_path: config.dataPath,
      log_path: config.logPath,
      epochs: config.epochs,
      batch_size: config.batchSize,
      val_batch_size: config.valBatchSize,
      lr: config.lr,
      num_workers: config.numWorkers,
      img_width: config.imgWidth,
      img_height: config.imgHeight,
    })

    if (response.data.status !== 'started') throw new Error(response.data.message || '训练启动失败')

    trainingPid.value = response.data.pid
    trainLogPath.value = response.data.log_path || ''
    trainErrorPath.value = response.data.error_path || ''
    localStorage.setItem(
      'last_train_context',
      JSON.stringify({
        datasetName: config.datasetName || selectedDatasetName.value,
        algorithmPath: config.algorithmPath,
        logPath: config.logPath,
        runName: response.data.run_name || '',
        runDir: response.data.run_dir || '',
      }),
    )
    persistDraft()
    logOutput.value = `训练已启动\nPID: ${response.data.pid}\n运行目录:\n${response.data.run_dir}\n\n命令:\n${response.data.command}\n`
    currentProgressLine.value = '等待训练输出...'
    startLogPolling()
    ElMessage.success('训练已启动')
  } catch (error: any) {
    isTraining.value = false
    progress.value = 0
    currentProgressLine.value = ''
    trainingPid.value = null
    trainErrorPath.value = ''
    stopLogPolling()
    errorOutput.value = error?.message || '训练启动失败'
    ElMessage.error('训练启动失败')
  }
}

const stopTraining = async () => {
  try {
    const response = await axios.post('/api/train/stop', { pid: trainingPid.value })
    if (response.data.status !== 'stopped' && response.data.status !== 'idle') {
      throw new Error(response.data.message || '停止训练失败')
    }
    isTraining.value = false
    progress.value = 0
    currentProgressLine.value = ''
    logOutput.value += `\n${response.data.message}\n`
    trainingPid.value = null
    trainErrorPath.value = ''
    stopLogPolling()
    ElMessage.success(response.data.message)
  } catch (error: any) {
    errorOutput.value = error?.message || '停止训练失败'
    ElMessage.error('停止训练失败')
  }
}

const fetchTrainLog = async () => {
  if (trainLogPath.value) {
    const response = await axios.get('/api/logs/content', { params: { path: trainLogPath.value, max_lines: 400 } })
    const fullLog = typeof response.data.content === 'string' ? response.data.content : logOutput.value
    logOutput.value = sanitizeTrainLog(fullLog) || logOutput.value
    updateProgressFromLog(fullLog)
  }
  if (trainErrorPath.value) {
    const errorResponse = await axios.get('/api/logs/content', { params: { path: trainErrorPath.value, max_lines: 200 } })
    errorOutput.value = errorResponse.data.content || ''
  }
  if (trainingPid.value) {
    const status = await axios.get('/api/train/status')
    const active = status.data.active || []
    const stillRunning = active.some((item: any) => item.pid === trainingPid.value)
    if (!stillRunning) {
      isTraining.value = false
      progress.value = 100
      currentProgressLine.value = ''
      trainingPid.value = null
      trainErrorPath.value = ''
      stopLogPolling()
      logOutput.value += '\n训练进程已结束。'
    }
  }
}

const restoreTrainingStatus = async () => {
  const status = await axios.get('/api/train/status')
  const active = status.data.active || []
  if (!active.length) return
  const latest = active[active.length - 1]
  isTraining.value = true
  trainingPid.value = latest.pid
  progress.value = Math.max(progress.value, 1)
  if (latest.run_dir) {
    trainLogPath.value = `${latest.run_dir}\\train.log`
    trainErrorPath.value = `${latest.run_dir}\\error.log`
  }
  logOutput.value = `检测到正在运行的训练任务\nPID: ${latest.pid}\n运行目录:\n${latest.run_dir || latest.workdir}\n\n命令:\n${latest.command}\n`
  startLogPolling()
}

const startLogPolling = () => {
  stopLogPolling()
  void fetchTrainLog()
  logTimer = window.setInterval(() => {
    void fetchTrainLog()
  }, 2000)
}

const stopLogPolling = () => {
  if (logTimer !== null) {
    window.clearInterval(logTimer)
    logTimer = null
  }
}

const saveCurrentConfig = async () => {
  const { value } = await ElMessageBox.prompt('请输入配置名称', '保存配置', {
    inputValue: `训练_${new Date().toLocaleDateString('zh-CN').replace(/\//g, '')}`,
  })
  if (!value) return
  localStorage.setItem(`train_config_${value}`, JSON.stringify(config))
  ElMessage.success(`配置已保存: ${value}`)
}

const loadSavedConfig = () => {
  const keys = Object.keys(localStorage).filter((key) => key.startsWith('train_config_'))
  if (keys.length === 0) {
    ElMessage.info('暂无历史配置')
    return
  }
  ElMessageBox.prompt('请输入要加载的配置名称', '加载配置', {
    inputValue: keys[0].replace('train_config_', ''),
  })
    .then(({ value }) => {
      const saved = localStorage.getItem(`train_config_${value}`)
      if (!saved) return
      Object.assign(config, JSON.parse(saved))
      selectedDatasetName.value = config.datasetName
      selectedModelName.value = config.algorithm
      persistDraft()
      ElMessage.success(`配置已加载: ${value}`)
    })
    .catch(() => {})
}

watch(
  () => ({
    selectedModelName: selectedModelName.value,
    selectedDatasetName: selectedDatasetName.value,
    pythonEnvName: pythonEnvName.value,
    recordTrainLogEnabled: recordTrainLogEnabled.value,
    config: { ...config },
  }),
  () => persistDraft(),
  { deep: true },
)

onMounted(async () => {
  try {
    const restored = restoreDraft()
    await loadModels()
    await loadDatasets()
    if (!restored && !config.valBatchSize) syncValBatchSize()
    await restoreTrainingStatus()
  } catch (error) {
    console.error(error)
    ElMessage.error('加载模型或数据集失败')
  }
})

onUnmounted(() => {
  stopLogPolling()
})
</script>

<style scoped>
.train-container { padding: 0; }
.page-title { color: var(--primary-color); font-size: 24px; font-weight: 800; margin-bottom: 20px; }
.train-content { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.config-panel, .monitor-panel { display: flex; flex-direction: column; gap: 16px; }
.config-card, .monitor-card { background: var(--bg-card) !important; border: 1px solid var(--border-color) !important; }
.config-card :deep(.el-card__header), .monitor-card :deep(.el-card__header) { color: var(--primary-color) !important; font-weight: 600; border-bottom: 1px solid var(--border-color) !important; }
.card-header, .label-with-help { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.help-button { width: 22px; height: 22px; min-height: 22px; padding: 0; font-weight: 700; }
.control-buttons { display: flex; flex-wrap: wrap; gap: 12px; }
.status-bar { margin-top: 16px; display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.device-text { color: var(--text-secondary); font-size: 13px; }
.progress-line { margin-top: 12px; padding: 10px 12px; border-radius: 10px; background: rgba(91, 141, 239, 0.08); color: var(--text-primary); font-family: Consolas, Monaco, monospace; font-size: 13px; white-space: nowrap; overflow-x: auto; }
.terminal-progress { margin-bottom: 12px; padding: 10px 12px; border-radius: 10px; background: rgba(91, 141, 239, 0.08); border: 1px solid rgba(91, 141, 239, 0.18); }
.terminal-progress-label { margin-bottom: 6px; color: var(--text-secondary); font-size: 12px; }
.terminal-progress-value { color: var(--text-primary); font-family: Consolas, Monaco, monospace; font-size: 13px; line-height: 1.5; white-space: nowrap; overflow-x: auto; }
.sample-grid { display: flex; flex-direction: column; gap: 12px; }
.sample-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.sample-header { color: var(--text-secondary); font-size: 13px; font-weight: 600; text-align: center; }
.sample-cell { min-height: 72px; border-radius: 12px; border: 1px dashed var(--border-color); display: flex; align-items: center; justify-content: center; color: var(--text-secondary); font-size: 13px; }
.info-dialog p { margin: 0 0 12px; line-height: 1.7; word-break: break-all; }
.log-textarea :deep(textarea), .error-textarea :deep(textarea) { resize: vertical; overflow-y: auto; }
@media (max-width: 1200px) { .train-content { grid-template-columns: 1fr; } }
</style>
