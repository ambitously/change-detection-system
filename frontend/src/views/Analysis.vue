<template>
  <div class="analysis-container">
    <h1 class="page-title">测试分析</h1>

    <el-tabs v-model="activeTab" class="analysis-tabs">
      <el-tab-pane label="test测试" name="test">
        <div class="test-layout">
          <div class="test-left">
            <el-card class="card">
              <template #header>训练权重路径</template>
              <el-form label-position="top">
                <el-form-item>
                  <div class="source-switch-row">
                    <span>默认目录</span>
                    <el-switch v-model="useDefaultWeightRoot" @change="toggleWeightSource('default')" />
                  </div>
                  <div class="inline-select">
                    <el-input :model-value="weightRoot || '未找到最近一次训练 run'" readonly :disabled="!useDefaultWeightRoot" />
                    <el-button @click="loadWeightOptions">刷新权重</el-button>
                  </div>
                </el-form-item>

                <el-form-item>
                  <div class="source-switch-row">
                    <span>手动目录</span>
                    <el-switch v-model="useManualWeightRoot" @change="toggleWeightSource('manual')" />
                  </div>
                  <PathSelector
                    v-model="manualWeightRoot"
                    placeholder="不训练时也可以手动选择 run 或权重根目录"
                    dialog-title="选择训练权重目录"
                    select-mode="directory"
                    :disabled="!useManualWeightRoot"
                  />
                </el-form-item>

                <el-form-item label="从当前目录勾选多个 .pth 文件">
                  <el-select
                    v-model="selectedWeightPaths"
                    multiple
                    collapse-tags
                    collapse-tags-tooltip
                    placeholder="可一次选择多个权重路径"
                    style="width: 100%"
                  >
                    <el-option
                      v-for="weight in weightOptions"
                      :key="weight.path"
                      :label="weight.path"
                      :value="weight.path"
                    />
                  </el-select>
                </el-form-item>

                <div class="selected-info">
                  <p>已选权重数: {{ selectedWeightPaths.length }}</p>
                </div>
              </el-form>
            </el-card>

            <el-card class="card">
              <template #header>测试配置</template>
              <el-form label-position="top">
                <el-form-item label="测试数据集">
                  <el-select v-model="selectedDatasetName" placeholder="从数据管理中选择" @change="onDatasetChange">
                    <el-option
                      v-for="ds in datasets"
                      :key="ds.name"
                      :label="`${ds.name} (训练:${ds.train_count || 0}, 测试:${ds.test_count || 0})`"
                      :value="ds.name"
                    />
                  </el-select>
                </el-form-item>
                <el-form-item label="输出图片目录（默认）">
                  <PathSelector
                    v-model="testForm.outputPath"
                    placeholder="默认是当前模型根目录下的 vis 文件夹"
                    dialog-title="选择输出图片目录"
                    select-mode="directory"
                  />
                </el-form-item>
                <el-form-item label="输出子目录名">
                  <el-input v-model="testForm.outputName" placeholder="默认按 模型名_test 命名" />
                </el-form-item>
                <el-form-item label="批次大小">
                  <el-input-number v-model="testForm.batchSize" :min="1" :max="16" />
                </el-form-item>
              </el-form>
            </el-card>

            <el-card class="card">
              <template #header>控制</template>
              <div class="control-buttons">
                <el-button type="primary" @click="startBatchTest" :loading="testing">开始批量 test</el-button>
                <el-button type="danger" @click="stopBatchTest" :disabled="!testing">停止</el-button>
                <el-button @click="clearTestRuntimeState" :disabled="testing">清除当前状态栏数据</el-button>
              </div>
              <div class="status-bar">
                <el-tag :type="testStatusType">{{ testStatusText }}</el-tag>
              </div>
              <el-progress v-if="testing || testProgress > 0" :percentage="testProgress" :status="testProgressStatus" />
            </el-card>
          </div>

          <div class="test-right">
            <el-card class="card">
              <template #header>测试日志</template>
              <div class="progress-box">
                <div class="progress-box-title">当前进度</div>
                <div class="progress-box-text">{{ testCurrentProgress }}</div>
              </div>
              <el-input v-model="testLog" type="textarea" :rows="18" readonly class="log-textarea" />
            </el-card>

            <el-card class="card error-card">
              <template #header>错误信息</template>
              <el-input v-model="testError" type="textarea" :rows="10" readonly class="error-textarea" />
            </el-card>

            <el-card class="card">
              <template #header>批量评估指标</template>
              <el-table :data="testResults" style="width: 100%">
                <el-table-column prop="model_name" label="模型名称" width="160" />
                <el-table-column prop="weight_name" label="权重名称" width="220" show-overflow-tooltip />
                <el-table-column prop="f1" label="F1" />
                <el-table-column prop="iou" label="IoU" />
                <el-table-column prop="precision" label="Precision" />
                <el-table-column prop="recall" label="Recall" />
                <el-table-column prop="acc" label="Accuracy" />
                <el-table-column label="操作" width="140">
                  <template #default="{ row }">
                    <el-button size="small" @click="saveWeightToModel(row)">保存到模型管理</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </el-card>
          </div>
        </div>
      </el-tab-pane>

      <el-tab-pane label="过拟合分析" name="overfit">
        <el-card class="card">
          <template #header>
            <div class="card-header">
              <span>选择训练日志文件</span>
              <el-button size="small" @click="loadLogFiles">刷新列表</el-button>
            </div>
          </template>

          <el-form label-position="top">
            <el-form-item>
              <div class="source-switch-row">
                <span>默认日志</span>
                <el-switch v-model="useDefaultLogPath" @change="toggleLogSource('default')" />
              </div>
              <el-select v-model="selectedLogPath" placeholder="选择日志文件" :disabled="!useDefaultLogPath">
                <el-option
                  v-for="log in logFiles"
                  :key="log.path"
                  :label="`${log.name} (${log.modified})`"
                  :value="log.path"
                />
              </el-select>
            </el-form-item>
            <el-form-item>
              <div class="source-switch-row">
                <span>手动日志</span>
                <el-switch v-model="useManualLogPath" @change="toggleLogSource('manual')" />
              </div>
              <div class="inline-select">
                <PathSelector
                  v-model="selectedLogPath"
                  placeholder="选择训练日志文件"
                  dialog-title="选择训练日志文件"
                  select-mode="file"
                  :disabled="!useManualLogPath"
                />
                <el-button type="primary" @click="analyzeLog">分析</el-button>
              </div>
            </el-form-item>
          </el-form>
        </el-card>

        <div class="stats-grid">
          <el-card v-for="stat in statCards" :key="stat.key" class="card stat-card">
            <div class="stat-title">{{ stat.label }}</div>
            <div class="stat-row">最高点: {{ stat.maxText }}</div>
            <div class="stat-row">最低点: {{ stat.minText }}</div>
          </el-card>
        </div>

        <div class="charts-grid">
          <el-card class="card chart-card">
            <template #header>Train / Val 对比</template>
            <div ref="compareChartRef" class="echarts-container"></div>
          </el-card>
          <el-card class="card chart-card">
            <template #header>F1 与 mIoU</template>
            <div ref="metricChartRef" class="echarts-container"></div>
          </el-card>
          <el-card class="card chart-card">
            <template #header>Accuracy</template>
            <div ref="accuracyChartRef" class="echarts-container"></div>
          </el-card>
          <el-card class="card chart-card">
            <template #header>Precision / Recall</template>
            <div ref="precisionRecallChartRef" class="echarts-container"></div>
          </el-card>
        </div>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import * as echarts from 'echarts'
import type { EChartsOption, SeriesOption } from 'echarts'
import { ElMessage, ElMessageBox } from 'element-plus'
import axios from 'axios'
import PathSelector from '../components/PathSelector.vue'

type LogFile = { name: string; path: string; modified: string }
type DatasetItem = { name: string; path: string; train_count?: number; test_count?: number }
type WeightOption = { name: string; path: string; run?: string; dataset?: string; modified?: string; size_mb?: number }
type ModelItem = { id?: string; name?: string; model_name?: string; weight_name?: string; algorithm_path?: string; weight_path?: string; source?: string }
type StatPoint = { epoch: number; value: number }
type TestResultItem = { model: string; model_name: string; weight_name: string; weight_path: string; f1: string; iou: string; precision: string; recall: string; acc: string }

const DRAFT_KEY = 'analysis_page_draft'
const activeTab = ref('test')
const selectedLogPath = ref('')
const logFiles = ref<LogFile[]>([])

const compareChartRef = ref<HTMLElement>()
const precisionRecallChartRef = ref<HTMLElement>()
const metricChartRef = ref<HTMLElement>()
const accuracyChartRef = ref<HTMLElement>()

let compareChart: echarts.ECharts | null = null
let precisionRecallChart: echarts.ECharts | null = null
let metricChart: echarts.ECharts | null = null
let accuracyChart: echarts.ECharts | null = null

const datasets = ref<DatasetItem[]>([])
const models = ref<ModelItem[]>([])
const selectedDatasetName = ref('')
const selectedWeightPaths = ref<string[]>([])
const weightOptions = ref<WeightOption[]>([])
const weightRoot = ref('')
const manualWeightRoot = ref('')
const useDefaultWeightRoot = ref(true)
const useManualWeightRoot = ref(false)
const useDefaultLogPath = ref(true)
const useManualLogPath = ref(false)
const selectedDataset = computed(() => datasets.value.find((item) => item.name === selectedDatasetName.value))

const testForm = reactive({ dataPath: '', outputPath: '', outputName: '', batchSize: 1 })
const testLog = ref('测试日志将显示在这里...')
const testError = ref('')
const testResults = ref<TestResultItem[]>([])
const testing = ref(false)
const testProgress = ref(0)
const testCurrentProgress = ref('等待开始批量 test')
const runningTestPid = ref<number | null>(null)
const stopTestRequested = ref(false)
const testLogPath = ref('')
const testErrorPath = ref('')
let restoringDraft = false

const analysisStats = reactive({
  val: { min: null as StatPoint | null, max: null as StatPoint | null },
  f1: { min: null as StatPoint | null, max: null as StatPoint | null },
  miou: { min: null as StatPoint | null, max: null as StatPoint | null },
  precision: { min: null as StatPoint | null, max: null as StatPoint | null },
  recall: { min: null as StatPoint | null, max: null as StatPoint | null },
  acc: { min: null as StatPoint | null, max: null as StatPoint | null },
})

const testStatusText = computed(() => (testing.value ? '测试中' : '待机'))
const testStatusType = computed(() => (testing.value ? 'success' : 'info'))
const testProgressStatus = computed(() => (testing.value ? '' : 'success'))
const formatStatText = (point: StatPoint | null) => !point ? '--' : `Epoch ${point.epoch}: ${point.value.toFixed(4)}`
const statCards = computed(() => [
  { key: 'val', label: 'Val Loss', maxText: formatStatText(analysisStats.val.max), minText: formatStatText(analysisStats.val.min) },
  { key: 'precision', label: 'Precision', maxText: formatStatText(analysisStats.precision.max), minText: formatStatText(analysisStats.precision.min) },
  { key: 'recall', label: 'Recall', maxText: formatStatText(analysisStats.recall.max), minText: formatStatText(analysisStats.recall.min) },
  { key: 'f1', label: 'F1', maxText: formatStatText(analysisStats.f1.max), minText: formatStatText(analysisStats.f1.min) },
  { key: 'miou', label: 'mIoU', maxText: formatStatText(analysisStats.miou.max), minText: formatStatText(analysisStats.miou.min) },
  { key: 'acc', label: 'Accuracy', maxText: formatStatText(analysisStats.acc.max), minText: formatStatText(analysisStats.acc.min) },
])

const persistDraft = () => {
  if (restoringDraft) return
  localStorage.setItem(DRAFT_KEY, JSON.stringify({
    activeTab: activeTab.value,
    selectedLogPath: selectedLogPath.value,
    selectedDatasetName: selectedDatasetName.value,
    selectedWeightPaths: [...selectedWeightPaths.value],
    manualWeightRoot: manualWeightRoot.value,
    useDefaultWeightRoot: useDefaultWeightRoot.value,
    useManualWeightRoot: useManualWeightRoot.value,
    useDefaultLogPath: useDefaultLogPath.value,
    useManualLogPath: useManualLogPath.value,
    testForm: { ...testForm },
    runtime: {
      testLog: testLog.value,
      testError: testError.value,
      testResults: testResults.value,
      testing: testing.value,
      testProgress: testProgress.value,
      testCurrentProgress: testCurrentProgress.value,
      runningTestPid: runningTestPid.value,
      testLogPath: testLogPath.value,
      testErrorPath: testErrorPath.value,
    },
  }))
}

const restoreDraft = () => {
  const saved = localStorage.getItem(DRAFT_KEY)
  if (!saved) return false
  try {
    restoringDraft = true
    const parsed = JSON.parse(saved)
    activeTab.value = parsed.activeTab || 'test'
    selectedLogPath.value = parsed.selectedLogPath || ''
    selectedDatasetName.value = parsed.selectedDatasetName || ''
    selectedWeightPaths.value = parsed.selectedWeightPaths || []
    manualWeightRoot.value = parsed.manualWeightRoot || ''
    useDefaultWeightRoot.value = parsed.useDefaultWeightRoot ?? !manualWeightRoot.value
    useManualWeightRoot.value = parsed.useManualWeightRoot ?? !!manualWeightRoot.value
    useDefaultLogPath.value = parsed.useDefaultLogPath ?? !parsed.selectedLogPath
    useManualLogPath.value = parsed.useManualLogPath ?? !!parsed.selectedLogPath
    Object.assign(testForm, parsed.testForm || {})
    const runtime = parsed.runtime || {}
    testLog.value = runtime.testLog || '测试日志将显示在这里...'
    testError.value = runtime.testError || ''
    testResults.value = runtime.testResults || []
    testing.value = Boolean(runtime.testing)
    testProgress.value = runtime.testProgress || 0
    testCurrentProgress.value = runtime.testCurrentProgress || '等待开始批量 test'
    runningTestPid.value = runtime.runningTestPid || null
    testLogPath.value = runtime.testLogPath || ''
    testErrorPath.value = runtime.testErrorPath || ''
    return true
  } catch {
    return false
  } finally {
    restoringDraft = false
  }
}

const toggleWeightSource = (type: 'default' | 'manual') => {
  if (type === 'default') {
    useDefaultWeightRoot.value = true
    useManualWeightRoot.value = false
  } else {
    useDefaultWeightRoot.value = false
    useManualWeightRoot.value = true
  }
  selectedWeightPaths.value = []
  persistDraft()
  void loadWeightOptions()
}

const toggleLogSource = (type: 'default' | 'manual') => {
  if (type === 'default') {
    useDefaultLogPath.value = true
    useManualLogPath.value = false
    if (!selectedLogPath.value && logFiles.value.length > 0) selectedLogPath.value = logFiles.value[0].path
  } else {
    useDefaultLogPath.value = false
    useManualLogPath.value = true
  }
  persistDraft()
}

const clearTestRuntimeState = () => {
  if (testing.value) return
  testLog.value = '测试日志将显示在这里...'
  testError.value = ''
  testResults.value = []
  testProgress.value = 0
  testCurrentProgress.value = '等待开始批量 test'
  runningTestPid.value = null
  testLogPath.value = ''
  testErrorPath.value = ''
  persistDraft()
}

const createAreaColor = (color: string) => new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: `${color}99` }, { offset: 1, color: `${color}12` }])
const baseOption = { backgroundColor: 'transparent', animation: false, tooltip: { trigger: 'axis', backgroundColor: 'rgba(15, 23, 42, 0.92)', borderColor: 'rgba(148, 163, 184, 0.25)', textStyle: { color: '#e2e8f0' } }, grid: { left: 56, right: 56, top: 56, bottom: 64 }, toolbox: { right: 10, feature: { dataZoom: {}, restore: {}, saveAsImage: {} }, iconStyle: { borderColor: '#64748b' } } }
const computeStats = (epochs: number[], values: number[]) => {
  if (!epochs.length || !values.length) return { min: null, max: null }
  let minIndex = 0
  let maxIndex = 0
  values.forEach((value, index) => { if (value < values[minIndex]) minIndex = index; if (value > values[maxIndex]) maxIndex = index })
  return { min: { epoch: epochs[minIndex], value: values[minIndex] }, max: { epoch: epochs[maxIndex], value: values[maxIndex] } }
}
const createSeries = (item: { name: string; data: number[]; color: string }): SeriesOption => ({ name: item.name, type: 'line', smooth: true, showSymbol: false, symbol: 'circle', symbolSize: 7, data: item.data, lineStyle: { color: item.color, width: 3 }, itemStyle: { color: item.color }, areaStyle: { color: createAreaColor(item.color) }, emphasis: { focus: 'series', itemStyle: { borderWidth: 2, borderColor: '#fff' } }, markPoint: { symbolSize: 52, label: { color: '#0f172a', fontWeight: 700, formatter: (params: any) => `${Number(params.value).toFixed(3)}` }, data: [{ type: 'max', name: 'max' }, { type: 'min', name: 'min' }] } })
const setChartOption = (chart: echarts.ECharts | null, title: string, xData: number[], series: Array<{ name: string; data: number[]; color: string }>) => {
  if (!chart) return
  const option: EChartsOption = { ...baseOption, title: { text: title, left: 'center', textStyle: { color: '#3563e9', fontSize: 15, fontWeight: 700 } }, legend: { top: 28, textStyle: { color: '#64748b' } }, xAxis: { type: 'category', data: xData, boundaryGap: false, axisLabel: { color: '#64748b' }, axisLine: { lineStyle: { color: '#cbd5e1' } } }, yAxis: { type: 'value', scale: true, axisLabel: { color: '#64748b' }, splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.18)' } } }, dataZoom: [{ type: 'inside', xAxisIndex: 0, filterMode: 'none', zoomOnMouseWheel: true, moveOnMouseMove: true, moveOnMouseWheel: false }, { type: 'inside', yAxisIndex: 0, filterMode: 'none', zoomOnMouseWheel: 'shift', moveOnMouseMove: 'shift', moveOnMouseWheel: false }, { type: 'slider', xAxisIndex: 0, height: 18, bottom: 18, brushSelect: false }, { type: 'slider', yAxisIndex: 0, width: 16, right: 14, brushSelect: false }], series: series.map(createSeries) }
  chart.setOption(option, true)
}
const initCharts = () => {
  if (compareChartRef.value) compareChart = echarts.init(compareChartRef.value)
  if (precisionRecallChartRef.value) precisionRecallChart = echarts.init(precisionRecallChartRef.value)
  if (metricChartRef.value) metricChart = echarts.init(metricChartRef.value)
  if (accuracyChartRef.value) accuracyChart = echarts.init(accuracyChartRef.value)
  setChartOption(compareChart, 'Train / Val', [], [{ name: 'Train Loss', data: [], color: '#4f46e5' }, { name: 'Val Loss', data: [], color: '#10b981' }])
  setChartOption(precisionRecallChart, 'Precision / Recall', [], [{ name: 'Precision', data: [], color: '#06b6d4' }, { name: 'Recall', data: [], color: '#8b5cf6' }])
  setChartOption(metricChart, 'F1 / mIoU', [], [{ name: 'F1', data: [], color: '#f59e0b' }, { name: 'mIoU', data: [], color: '#ef4444' }])
  setChartOption(accuracyChart, 'Accuracy', [], [{ name: 'Accuracy', data: [], color: '#22c55e' }])
}
const resetOverfitStats = () => { Object.assign(analysisStats.val, { min: null, max: null }); Object.assign(analysisStats.f1, { min: null, max: null }); Object.assign(analysisStats.miou, { min: null, max: null }); Object.assign(analysisStats.precision, { min: null, max: null }); Object.assign(analysisStats.recall, { min: null, max: null }); Object.assign(analysisStats.acc, { min: null, max: null }) }
const loadLogFiles = async () => { const response = await axios.get('/api/logs/list'); logFiles.value = response.data; if (selectedLogPath.value && logFiles.value.some((item) => item.path === selectedLogPath.value)) return; if (!selectedLogPath.value && logFiles.value.length > 0) selectedLogPath.value = logFiles.value[0].path }
const analyzeLog = async () => {
  if (!selectedLogPath.value) return ElMessage.warning('请先选择训练日志文件')
  const response = await axios.get('/api/logs/parse', { params: { file_path: selectedLogPath.value } })
  const trainLosses = response.data.train_losses || []
  const valLosses = response.data.val_losses || []
  const epochs = trainLosses.map((item: any) => item.epoch)
  const trainValues = trainLosses.map((item: any) => item.loss)
  const valValues = valLosses.map((item: any) => item.loss)
  const valEpochs = valLosses.map((item: any) => item.epoch)
  const f1Scores = response.data.f1_scores || []
  const miouScores = response.data.miou_scores || []
  const precisionScores = response.data.precision_scores || []
  const recallScores = response.data.recall_scores || []
  const accScores = response.data.acc_scores || []
  const metricEpochs = epochs.slice(0, Math.max(f1Scores.length, miouScores.length))
  const prEpochs = epochs.slice(0, Math.max(precisionScores.length, recallScores.length))
  const accEpochs = epochs.slice(0, accScores.length)
  if (!trainValues.length && !valValues.length && !f1Scores.length && !miouScores.length && !precisionScores.length && !recallScores.length && !accScores.length) {
    resetOverfitStats()
    setChartOption(compareChart, 'Train / Val', [], [{ name: 'Train Loss', data: [], color: '#4f46e5' }, { name: 'Val Loss', data: [], color: '#10b981' }])
    setChartOption(precisionRecallChart, 'Precision / Recall', [], [{ name: 'Precision', data: [], color: '#06b6d4' }, { name: 'Recall', data: [], color: '#8b5cf6' }])
    setChartOption(metricChart, 'F1 / mIoU', [], [{ name: 'F1', data: [], color: '#f59e0b' }, { name: 'mIoU', data: [], color: '#ef4444' }])
    setChartOption(accuracyChart, 'Accuracy', [], [{ name: 'Accuracy', data: [], color: '#22c55e' }])
    return ElMessage.warning('未从该日志中解析到训练曲线数据')
  }
  Object.assign(analysisStats.val, computeStats(valEpochs, valValues))
  Object.assign(analysisStats.f1, computeStats(metricEpochs, f1Scores))
  Object.assign(analysisStats.miou, computeStats(metricEpochs, miouScores))
  Object.assign(analysisStats.precision, computeStats(prEpochs, precisionScores))
  Object.assign(analysisStats.recall, computeStats(prEpochs, recallScores))
  Object.assign(analysisStats.acc, computeStats(accEpochs, accScores))
  setChartOption(compareChart, 'Train / Val', epochs, [{ name: 'Train Loss', data: trainValues, color: '#4f46e5' }, { name: 'Val Loss', data: valValues, color: '#10b981' }])
  setChartOption(precisionRecallChart, 'Precision / Recall', prEpochs, [{ name: 'Precision', data: precisionScores, color: '#06b6d4' }, { name: 'Recall', data: recallScores, color: '#8b5cf6' }])
  setChartOption(metricChart, 'F1 / mIoU', metricEpochs, [{ name: 'F1', data: f1Scores, color: '#f59e0b' }, { name: 'mIoU', data: miouScores, color: '#ef4444' }])
  setChartOption(accuracyChart, 'Accuracy', accEpochs, [{ name: 'Accuracy', data: accScores, color: '#22c55e' }])
}
const loadDatasets = async () => { const response = await axios.get('/api/datasets'); datasets.value = response.data; if (selectedDatasetName.value && selectedDataset.value) return onDatasetChange(); if (!selectedDatasetName.value && datasets.value.length > 0) { selectedDatasetName.value = datasets.value[0].name; onDatasetChange() } }
const loadModels = async () => { const response = await axios.get('/api/models'); models.value = response.data }
const syncOutputName = () => {
  const firstWeightPath = selectedWeightPaths.value[0]
  if (!firstWeightPath) return
  const meta = resolveModelMetaFromWeight(firstWeightPath)
  const modelName = meta?.model_name || meta?.name || resolveModelRootFromWeight(firstWeightPath).split('\\').pop() || ''
  if (modelName) testForm.outputName = `${modelName}_test`
}
const onDatasetChange = () => { if (!selectedDataset.value) return; testForm.dataPath = selectedDataset.value.path; if (!testForm.outputName) syncOutputName(); persistDraft() }
const resolveModelRootFromWeight = (weightPath: string) => {
  const matched = models.value.find((item) => item.weight_path === weightPath)
  if (matched?.algorithm_path) return matched.algorithm_path
  const rawContext = localStorage.getItem('last_train_context')
  if (rawContext) {
    try {
      return JSON.parse(rawContext).algorithmPath || ''
    } catch {}
  }
  return ''
}
const resolveModelMetaFromWeight = (weightPath: string) => models.value.find((item) => item.weight_path === weightPath)
const resolveDraftWeightRoot = () => { const rawTrainDraft = localStorage.getItem('train_config_draft'); if (!rawTrainDraft) return ''; try { const parsed = JSON.parse(rawTrainDraft); const draftConfig = parsed.config || {}; const logPath = (draftConfig.logPath || '').trim(); const datasetName = (draftConfig.datasetName || parsed.selectedDatasetName || '').trim(); if (logPath && datasetName) return `${logPath}\\${datasetName}`; return logPath } catch { return '' } }
const loadWeightOptions = async () => {
  const rawContext = localStorage.getItem('last_train_context')
  let preferredRoot = ''
  if (useManualWeightRoot.value) preferredRoot = manualWeightRoot.value.trim(); else preferredRoot = resolveDraftWeightRoot()
  if (!preferredRoot && rawContext) { try { const parsed = JSON.parse(rawContext); preferredRoot = parsed.runDir || parsed.logPath || '' } catch {} }
  if (rawContext) { try { const parsed = JSON.parse(rawContext); if (!testForm.outputPath && parsed.algorithmPath) testForm.outputPath = `${parsed.algorithmPath}\\vis` } catch {} }
  weightRoot.value = preferredRoot
  const response = await axios.get('/api/weights/list', { params: preferredRoot ? { root: preferredRoot } : {} })
  weightOptions.value = response.data
  selectedWeightPaths.value = selectedWeightPaths.value.filter((path) => weightOptions.value.some((item) => item.path === path))
  if (selectedWeightPaths.value.length === 0) selectedWeightPaths.value = weightOptions.value.slice(0, 1).map((item) => item.path)
  const defaultRoot = selectedWeightPaths.value[0] ? resolveModelRootFromWeight(selectedWeightPaths.value[0]) : ''
  if (defaultRoot) testForm.outputPath = `${defaultRoot}\\vis`
  syncOutputName()
  persistDraft()
}
const parseTestMetrics = (content: string) => { const match = content.match(/F1_score = ([0-9.]+), IoU = ([0-9.]+), Pre = ([0-9.]+), Recall = ([0-9.]+), Acc = ([0-9.]+)/); return match ? { f1: match[1], iou: match[2], precision: match[3], recall: match[4], acc: match[5] } : null }
const waitForTestFinish = async (pid: number, logPath: string, errorPath: string) => { while (true) { const logResponse = await axios.get('/api/logs/content', { params: { path: logPath, max_lines: 600 } }); testLog.value = logResponse.data.content || testLog.value; if (errorPath) { const errorResponse = await axios.get('/api/logs/content', { params: { path: errorPath, max_lines: 300 } }); testError.value = errorResponse.data.content || '' } persistDraft(); const status = await axios.get('/api/test/status'); const active = status.data.active || []; const stillRunning = active.some((item: any) => item.pid === pid); if (stopTestRequested.value) return ''; if (!stillRunning) return testLog.value; await new Promise((resolve) => window.setTimeout(resolve, 1500)) } }
const restoreBatchTestStatus = async () => {
  const status = await axios.get('/api/test/status')
  const active = status.data.active || []
  if (!active.length || !runningTestPid.value) return
  const latest = active.find((item: any) => item.pid === runningTestPid.value) || active[active.length - 1]
  testing.value = true
  runningTestPid.value = latest.pid
  testProgress.value = Math.max(testProgress.value, 1)
  if (!testCurrentProgress.value || testCurrentProgress.value === '等待开始批量 test') testCurrentProgress.value = `运行中 | PID ${latest.pid}`
}
const startBatchTest = async () => {
  const errors: string[] = []
  if (selectedWeightPaths.value.length === 0) errors.push('请至少勾选一个权重')
  if (!testForm.dataPath) errors.push('请选择数据集')
  if (!testForm.outputPath) errors.push('请设置输出目录')
  if (errors.length > 0) { testError.value = errors.join('\n'); return ElMessage.error('批量 test 启动失败') }
  try {
    testing.value = true; stopTestRequested.value = false; testProgress.value = 0; testResults.value = []; testError.value = ''; testLog.value = '开始批量执行 test.py ...\n'; testCurrentProgress.value = '准备启动...'; testLogPath.value = ''; testErrorPath.value = ''
    const selectedWeights = weightOptions.value.filter((item) => selectedWeightPaths.value.includes(item.path))
    for (let index = 0; index < selectedWeights.length; index += 1) {
      if (stopTestRequested.value) break
      const weight = selectedWeights[index]
      testCurrentProgress.value = `${index + 1}/${selectedWeights.length} | ${weight.path}`
      testLog.value += `\n[${index + 1}/${selectedWeights.length}] 启动权重: ${weight.path}\n`
      const response = await axios.post('/api/test/start', { algorithm_path: resolveModelRootFromWeight(weight.path), dataset_name: selectedDatasetName.value, split: 'test', output_name: `${testForm.outputName || selectedDatasetName.value}_${index + 1}`, model_path: weight.path, data_path: testForm.dataPath, output_path: testForm.outputPath, batch_size: testForm.batchSize, fuse_block: 3 })
      if (response.data.status !== 'started') throw new Error(response.data.message || 'test 启动失败')
      runningTestPid.value = response.data.pid
      testLogPath.value = response.data.log_path || ''
      testErrorPath.value = response.data.error_path || ''
      persistDraft()
      const finalLog = await waitForTestFinish(response.data.pid, testLogPath.value, testErrorPath.value)
      runningTestPid.value = null
      if (stopTestRequested.value) break
      const metrics = parseTestMetrics(finalLog)
      const meta = resolveModelMetaFromWeight(weight.path)
      testResults.value.push({ model: weight.path, model_name: meta?.model_name || meta?.name || meta?.algorithm_path?.split('\\').pop() || 'model', weight_name: meta?.weight_name || weight.path.split('\\').pop() || '', weight_path: weight.path, f1: metrics?.f1 || '-', iou: metrics?.iou || '-', precision: metrics?.precision || '-', recall: metrics?.recall || '-', acc: metrics?.acc || '-' })
      testProgress.value = Math.round(((index + 1) / selectedWeights.length) * 100)
      testCurrentProgress.value = `已完成 ${index + 1}/${selectedWeights.length}`
      persistDraft()
    }
    if (stopTestRequested.value) { testLog.value += '\n批量 test 已手动停止。\n'; testCurrentProgress.value = '已手动停止'; ElMessage.success('批量 test 已停止') } else { testCurrentProgress.value = `批量 test 完成，共 ${selectedWeights.length} 个权重`; ElMessage.success('批量 test 完成') }
  } catch (error: any) {
    testCurrentProgress.value = '执行失败'
    testError.value = error?.message || '批量 test 失败'; ElMessage.error('批量 test 失败')
  } finally {
    testing.value = false; runningTestPid.value = null; persistDraft()
  }
}
const stopBatchTest = async () => { stopTestRequested.value = true; testCurrentProgress.value = '正在停止...'; if (!runningTestPid.value) { testing.value = false; testCurrentProgress.value = '已停止'; persistDraft(); return } try { const response = await axios.post('/api/test/stop', { pid: runningTestPid.value }); if (response.data.status !== 'stopped' && response.data.status !== 'idle') throw new Error(response.data.message || '停止测试失败'); testLog.value += `\n${response.data.message}\n`; testCurrentProgress.value = '已停止'; persistDraft(); ElMessage.success(response.data.message) } catch (error: any) { testCurrentProgress.value = '停止失败'; testError.value = error?.message || '停止测试失败'; ElMessage.error('停止测试失败') } }
const saveWeightToModel = async (row: TestResultItem) => {
  const meta = resolveModelMetaFromWeight(row.weight_path)
  const resolvedModelName = row.model_name || meta?.model_name || meta?.name || resolveModelRootFromWeight(row.weight_path).split('\\').pop() || 'model'
  const defaultWeightName = row.weight_name || row.weight_path.split('\\').pop() || 'weight.pth'
  const { value } = await ElMessageBox.prompt('请输入要保存的权重名称', '保存权重到模型管理', {
    inputValue: defaultWeightName,
    confirmButtonText: '保存',
    cancelButtonText: '取消',
  })
  const weightName = (value || defaultWeightName).trim() || defaultWeightName
  await axios.post('/api/models/save-best', {
    model_name: resolvedModelName,
    weight_name: weightName,
    name: resolvedModelName,
    filename: weightName,
    algorithm_path: resolveModelRootFromWeight(row.weight_path),
    weight_path: row.weight_path,
    dataset: selectedDatasetName.value,
    run: 'saved_from_test',
    source: 'best_weight',
  })
  await loadModels()
  ElMessage.success('权重已保存到模型管理')
}
const handleResize = () => { compareChart?.resize(); precisionRecallChart?.resize(); metricChart?.resize(); accuracyChart?.resize() }
watch(manualWeightRoot, () => { persistDraft(); if (useManualWeightRoot.value) void loadWeightOptions() })
watch(selectedWeightPaths, (value) => {
  if (!value.length) return
  const root = resolveModelRootFromWeight(value[0])
  if (root) testForm.outputPath = `${root}\\vis`
  syncOutputName()
  persistDraft()
})
watch(selectedLogPath, async (value, oldValue) => { if (!value || value === oldValue) return; persistDraft(); if (activeTab.value !== 'overfit') return; await analyzeLog() })
watch(activeTab, async (value) => { persistDraft(); if (value !== 'overfit') return; await nextTick(); handleResize(); if (selectedLogPath.value) await analyzeLog() })
watch(() => ({ activeTab: activeTab.value, selectedLogPath: selectedLogPath.value, selectedDatasetName: selectedDatasetName.value, selectedWeightPaths: [...selectedWeightPaths.value], manualWeightRoot: manualWeightRoot.value, useDefaultWeightRoot: useDefaultWeightRoot.value, useManualWeightRoot: useManualWeightRoot.value, useDefaultLogPath: useDefaultLogPath.value, useManualLogPath: useManualLogPath.value, testForm: { ...testForm } }), () => persistDraft(), { deep: true })
onMounted(async () => { await nextTick(); initCharts(); window.addEventListener('resize', handleResize); try { restoreDraft(); await Promise.all([loadLogFiles(), loadDatasets(), loadModels(), loadWeightOptions(), restoreBatchTestStatus()]); if (activeTab.value === 'overfit' && selectedLogPath.value) await analyzeLog() } catch (error) { console.error(error); ElMessage.error('加载测试分析页面数据失败') } })
onUnmounted(() => { window.removeEventListener('resize', handleResize) })
</script>

<style scoped>
.analysis-container { padding: 0; }
.page-title { color: var(--primary-color); font-size: 24px; font-weight: 800; margin-bottom: 20px; }
.analysis-tabs :deep(.el-tabs__item) { font-weight: 600; }
.card { background: var(--bg-card) !important; border: 1px solid var(--border-color) !important; margin-bottom: 16px; }
.card :deep(.el-card__header) { color: var(--primary-color) !important; font-weight: 600; border-bottom: 1px solid var(--border-color) !important; }
.card-header, .inline-select { display: flex; gap: 12px; align-items: center; }
.inline-select > :first-child { flex: 1; }
.source-switch-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 10px; color: var(--text-secondary); }
.stats-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin-bottom: 16px; }
.stat-card { min-height: 120px; }
.stat-title { color: var(--primary-color); font-size: 15px; font-weight: 700; margin-bottom: 12px; }
.stat-row { color: var(--text-secondary); line-height: 1.8; }
.charts-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.echarts-container { height: 420px; }
.test-layout { display: grid; grid-template-columns: minmax(420px, 480px) minmax(0, 1fr); gap: 20px; align-items: start; }
.test-left, .test-right { display: flex; flex-direction: column; gap: 16px; }
.control-buttons { display: flex; gap: 12px; flex-wrap: wrap; }
.selected-info p { color: var(--text-secondary); margin: 0; }
.status-bar { margin-top: 12px; }
.progress-box { margin-bottom: 14px; padding: 12px 14px; border: 1px solid var(--border-color); border-radius: 12px; background: rgba(53, 99, 233, 0.06); }
.progress-box-title { color: var(--primary-color); font-size: 13px; font-weight: 700; margin-bottom: 6px; }
.progress-box-text { color: var(--text-secondary); font-family: Consolas, Monaco, monospace; word-break: break-all; }
.log-textarea :deep(.el-textarea__inner), .error-textarea :deep(.el-textarea__inner) { min-height: 240px; resize: vertical; overflow-y: auto !important; font-family: Consolas, Monaco, monospace; }
:deep(.el-table) { background: transparent !important; color: var(--text-primary) !important; border-color: var(--border-color) !important; }
:deep(.el-table::before) { background: var(--border-color) !important; }
:deep(.el-table__inner-wrapper),
:deep(.el-table__header-wrapper),
:deep(.el-table__body-wrapper),
:deep(.el-table__border-left-patch),
:deep(.el-table__body),
:deep(.el-table__header) { background: #ffffff !important; }
:deep(.el-table th.el-table__cell) { background: #ffffff !important; color: var(--primary-color) !important; border-bottom: 1px solid var(--border-color) !important; }
:deep(.el-table td.el-table__cell) { background: #ffffff !important; color: var(--text-primary) !important; border-bottom: 1px solid var(--border-color) !important; }
:deep(.el-table__row),
:deep(.el-table__body tr),
:deep(.el-table__body tbody tr) { background: #ffffff !important; }
:deep(.el-table__body tr:hover > td.el-table__cell),
:deep(.el-table__body tr.hover-row > td.el-table__cell),
:deep(.el-table__body tr.current-row > td.el-table__cell),
:deep(.el-table__body tbody tr:hover > td) { background: rgba(53, 99, 233, 0.08) !important; color: var(--text-primary) !important; }
@media (max-width: 1200px) { .test-layout, .charts-grid, .stats-grid { grid-template-columns: 1fr; } }
</style>
