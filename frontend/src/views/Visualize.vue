<template>
  <div class="visualize-container">
    <h1 class="page-title">图片可视化</h1>

    <div class="visualize-content">
      <div class="config-panel">
        <el-card class="card">
          <template #header>路径配置</template>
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

            <el-form-item label="预测图目录">
              <PathSelector
                v-model="predPath"
                placeholder="选择预测图目录"
                dialog-title="选择预测图目录"
                select-mode="directory"
              />
            </el-form-item>

            <el-form-item label="差异图输出目录（默认）">
              <el-input v-model="diffOutputPath" readonly />
            </el-form-item>

            <el-form-item label="拼接图输出目录（默认）">
              <el-input v-model="concatOutputPath" readonly />
            </el-form-item>
          </el-form>
        </el-card>

        <el-card class="card">
          <template #header>选项</template>
          <el-form label-position="top">
            <el-form-item label="数据划分">
              <el-select v-model="splitType">
                <el-option label="test" value="test" />
                <el-option label="val" value="val" />
                <el-option label="train" value="train" />
                <el-option label="full" value="full" />
              </el-select>
            </el-form-item>

            <el-form-item label="图片间距">
              <el-input-number v-model="gap" :min="0" :max="100" :step="5" />
              <span class="unit">px</span>
            </el-form-item>

            <el-checkbox v-model="autoConcat">生成差异图后自动生成拼接图</el-checkbox>
          </el-form>
        </el-card>

        <el-card class="card">
          <template #header>操作</template>
          <div class="action-buttons">
            <el-button type="primary" @click="generateDiff" :loading="generating.diff">生成差异图</el-button>
            <el-button type="primary" @click="generateConcat" :loading="generating.concat">生成拼接图</el-button>
            <el-button type="primary" @click="generateAll" :loading="generating.all">一键生成全部</el-button>
            <el-button @click="refreshPreviewImages">刷新结果图</el-button>
            <el-button @click="clearPreview">清空预览</el-button>
          </div>
        </el-card>
      </div>

      <div class="output-panel">
        <el-card class="card preview-card">
          <template #header>结果预览</template>

          <div v-if="selectedPreviewImage" class="hero-preview">
            <img :src="buildImageUrl(selectedPreviewImage.path)" :alt="selectedPreviewImage.name" />
            <div class="hero-caption">{{ selectedPreviewImage.name }}</div>
          </div>
          <div v-else class="empty-preview">处理完成后会在这里显示拼接图</div>

          <div class="preview-grid">
            <button
              v-for="image in previewImages"
              :key="image.path"
              class="preview-thumb"
              :class="{ active: selectedPreviewImage?.path === image.path }"
              @click="selectedPreviewImage = image"
            >
              <img :src="buildImageUrl(image.path)" :alt="image.name" />
              <span>{{ image.name }}</span>
            </button>
          </div>
        </el-card>

        <el-card class="card">
          <template #header>说明</template>
          <div class="info-text">
            <h4>当前脚本来源</h4>
            <p>这里已经直接接入你提供的 <code>draw_difference.py</code> 和 <code>concat_4image.py</code> 逻辑，页面点击后会真实执行后端脚本。</p>
            <h4>生成结果</h4>
            <p>差异图会输出 TP / TN / FP / FN 评估图，拼接图会把 Time A、Time B、Label、Raw Predict、Evaluation 连在一起显示。</p>
          </div>
        </el-card>

        <el-card class="card log-card">
          <template #header>处理日志</template>
          <el-input v-model="logOutput" type="textarea" :rows="16" readonly class="log-textarea" />
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'
import PathSelector from '../components/PathSelector.vue'

type DatasetItem = {
  name: string
  path: string
  train_count?: number
  test_count?: number
}

type PreviewImage = {
  name: string
  path: string
  modified?: string
}

const DRAFT_KEY = 'visualize_page_draft'

const datasets = ref<DatasetItem[]>([])
const selectedDatasetName = ref('')
const datasetPath = ref('')
const predPath = ref('')
const diffOutputPath = ref('')
const concatOutputPath = ref('')
const splitType = ref('test')
const gap = ref(20)
const autoConcat = ref(true)
const logOutput = ref('处理日志将显示在这里...')
const previewImages = ref<PreviewImage[]>([])
const selectedPreviewImage = ref<PreviewImage | null>(null)
const lastAutoDiffPath = ref('')
const lastAutoConcatPath = ref('')
let restoringDraft = false

const generating = reactive({
  diff: false,
  concat: false,
  all: false,
})

const normalizeDir = (value: string) => (value || '').replace(/[\\/]+$/, '')

const buildDerivedPaths = (basePath: string) => {
  const base = normalizeDir(basePath)
  return {
    diff: base ? `${base}\\draw_difference` : '',
    concat: base ? `${base}\\concat_5imgs_result` : '',
  }
}

const syncDerivedOutputPaths = (force = false) => {
  const { diff, concat } = buildDerivedPaths(predPath.value)
  if (!diff || !concat) return

  if (force || !diffOutputPath.value || diffOutputPath.value === lastAutoDiffPath.value) {
    diffOutputPath.value = diff
  }
  if (force || !concatOutputPath.value || concatOutputPath.value === lastAutoConcatPath.value) {
    concatOutputPath.value = concat
  }

  lastAutoDiffPath.value = diff
  lastAutoConcatPath.value = concat
}

const persistDraft = () => {
  if (restoringDraft) return
  localStorage.setItem(
    DRAFT_KEY,
    JSON.stringify({
      selectedDatasetName: selectedDatasetName.value,
      datasetPath: datasetPath.value,
      predPath: predPath.value,
      diffOutputPath: diffOutputPath.value,
      concatOutputPath: concatOutputPath.value,
      splitType: splitType.value,
      gap: gap.value,
      autoConcat: autoConcat.value,
    }),
  )
}

const restoreDraft = () => {
  const saved = localStorage.getItem(DRAFT_KEY)
  if (!saved) return false
  try {
    restoringDraft = true
    const parsed = JSON.parse(saved)
    selectedDatasetName.value = parsed.selectedDatasetName || ''
    datasetPath.value = parsed.datasetPath || ''
    predPath.value = parsed.predPath || ''
    diffOutputPath.value = parsed.diffOutputPath || ''
    concatOutputPath.value = parsed.concatOutputPath || ''
    splitType.value = parsed.splitType || 'test'
    gap.value = parsed.gap ?? 20
    autoConcat.value = parsed.autoConcat ?? true
    const derived = buildDerivedPaths(predPath.value)
    lastAutoDiffPath.value = derived.diff
    lastAutoConcatPath.value = derived.concat
    return true
  } catch {
    return false
  } finally {
    restoringDraft = false
  }
}

const appendLog = (text: string) => {
  logOutput.value = `${logOutput.value}\n${text}`.trim()
}

const buildImageUrl = (path: string) => `/api/files/image?path=${encodeURIComponent(path)}`

const clearPreview = () => {
  previewImages.value = []
  selectedPreviewImage.value = null
  logOutput.value = '结果预览已清空。'
}

const getPreviewRoot = () => concatOutputPath.value || diffOutputPath.value

const PREVIEW_LIMIT = 24

const refreshPreviewImages = async () => {
  const root = getPreviewRoot()
  if (!root) return
  const response = await axios.get('/api/visualize/images', {
    params: { root, limit: PREVIEW_LIMIT },
  })
  previewImages.value = response.data.images || []
  selectedPreviewImage.value = previewImages.value[0] || null
}

const loadConfig = async (restored: boolean) => {
  const response = await axios.get('/api/config')
  const algorithmRoot = response.data?.algorithm_root || ''
  if (!predPath.value && algorithmRoot) predPath.value = `${algorithmRoot}\\vis`
  syncDerivedOutputPaths(!restored)
}

const loadDatasets = async () => {
  const response = await axios.get('/api/datasets')
  datasets.value = response.data
  if (selectedDatasetName.value && datasets.value.some((item) => item.name === selectedDatasetName.value)) {
    onDatasetChange()
    return
  }
  if (!selectedDatasetName.value && datasets.value.length > 0) {
    selectedDatasetName.value = datasets.value[0].name
    onDatasetChange()
  }
}

const onDatasetChange = () => {
  const selected = datasets.value.find((item) => item.name === selectedDatasetName.value)
  if (!selected) return
  datasetPath.value = selected.path
  persistDraft()
}

const validateInputs = () => {
  if (!datasetPath.value) return ElMessage.warning('请先选择数据集路径'), false
  if (!predPath.value) return ElMessage.warning('请先选择预测图目录'), false
  if (!diffOutputPath.value) return ElMessage.warning('请先选择差异图输出目录'), false
  if (!concatOutputPath.value) return ElMessage.warning('请先选择拼接图输出目录'), false
  return true
}

const createPayload = () => ({
  dataset_path: datasetPath.value,
  pred_path: predPath.value,
  diff_output_path: diffOutputPath.value,
  concat_output_path: concatOutputPath.value,
  split: splitType.value,
  gap: gap.value,
  auto_concat: autoConcat.value,
})

const handleVisualResponse = async (response: any, successMessage: string) => {
  appendLog(response.data.output || successMessage)
  if (response.data.status !== 'success') throw new Error(response.data.output || '处理失败')
  const images = response.data.images || []
  previewImages.value = images
  selectedPreviewImage.value = images[0] || null
  if (!images.length) await refreshPreviewImages()
  ElMessage.success(successMessage)
}

const generateDiff = async () => {
  if (!validateInputs()) return
  generating.diff = true
  logOutput.value = '开始生成差异图...'
  try {
    const response = await axios.post('/api/visualize/diff', createPayload())
    await handleVisualResponse(response, '差异图生成完成')
  } catch (error: any) {
    appendLog(error?.message || '差异图生成失败')
    ElMessage.error('差异图生成失败')
  } finally {
    generating.diff = false
  }
}

const generateConcat = async () => {
  if (!validateInputs()) return
  generating.concat = true
  logOutput.value = '开始生成拼接图...'
  try {
    const response = await axios.post('/api/visualize/concat', createPayload())
    await handleVisualResponse(response, '拼接图生成完成')
  } catch (error: any) {
    appendLog(error?.message || '拼接图生成失败')
    ElMessage.error('拼接图生成失败')
  } finally {
    generating.concat = false
  }
}

const generateAll = async () => {
  if (!validateInputs()) return
  generating.all = true
  logOutput.value = '开始一键生成差异图和拼接图...'
  try {
    const response = await axios.post('/api/visualize/all', createPayload())
    await handleVisualResponse(response, '全部图片生成完成')
  } catch (error: any) {
    appendLog(error?.message || '一键生成失败')
    ElMessage.error('一键生成失败')
  } finally {
    generating.all = false
  }
}

watch(
  () => ({
    selectedDatasetName: selectedDatasetName.value,
    datasetPath: datasetPath.value,
    predPath: predPath.value,
    diffOutputPath: diffOutputPath.value,
    concatOutputPath: concatOutputPath.value,
    splitType: splitType.value,
    gap: gap.value,
    autoConcat: autoConcat.value,
  }),
  () => persistDraft(),
  { deep: true },
)

watch(predPath, () => {
  if (restoringDraft) return
  syncDerivedOutputPaths(true)
  persistDraft()
})

onMounted(async () => {
  try {
    const restored = restoreDraft()
    await Promise.all([loadDatasets(), loadConfig(restored)])
    await refreshPreviewImages()
  } catch (error) {
    console.error(error)
    ElMessage.error('加载可视化页面失败')
  }
})
</script>

<style scoped>
.visualize-container { padding: 0; }
.page-title { color: var(--primary-color); font-size: 24px; font-weight: 800; margin-bottom: 20px; }
.visualize-content { display: grid; grid-template-columns: 1fr 1.15fr; gap: 20px; }
.config-panel, .output-panel { display: flex; flex-direction: column; gap: 16px; }
.card { background: var(--bg-card) !important; border: 1px solid var(--border-color) !important; }
.card :deep(.el-card__header) { color: var(--primary-color) !important; font-weight: 600; border-bottom: 1px solid var(--border-color) !important; }
.unit { color: var(--text-secondary); margin-left: 8px; }
.action-buttons { display: flex; flex-direction: column; gap: 12px; }
.preview-card { min-height: 520px; }
.hero-preview { background: #f8fbff; border: 1px dashed var(--border-color); border-radius: 14px; padding: 12px; margin-bottom: 16px; }
.hero-preview img { width: 100%; max-height: 360px; object-fit: contain; display: block; background: #0f172a; border-radius: 10px; }
.hero-caption { margin-top: 10px; color: var(--text-secondary); font-size: 13px; text-align: center; }
.empty-preview { min-height: 180px; display: flex; align-items: center; justify-content: center; border: 1px dashed var(--border-color); border-radius: 14px; color: var(--text-secondary); }
.preview-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; max-height: 360px; overflow-y: auto; padding-right: 4px; }
.preview-thumb { border: 1px solid var(--border-color); border-radius: 12px; background: #fff; padding: 8px; cursor: pointer; text-align: left; transition: 0.2s ease; }
.preview-thumb.active { border-color: var(--primary-color); box-shadow: 0 10px 24px rgba(91, 141, 239, 0.14); }
.preview-thumb img { width: 100%; height: 96px; object-fit: contain; background: #0f172a; border-radius: 8px; display: block; }
.preview-thumb span { display: block; margin-top: 8px; color: var(--text-secondary); font-size: 12px; word-break: break-all; }
.info-text h4 { margin: 0 0 10px; color: var(--primary-color); }
.info-text p { margin: 0 0 14px; color: var(--text-secondary); line-height: 1.7; }
.log-textarea :deep(.el-textarea__inner) { min-height: 260px; resize: vertical; overflow-y: auto !important; font-family: Consolas, Monaco, monospace; }
@media (max-width: 1200px) {
  .visualize-content { grid-template-columns: 1fr; }
  .preview-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
