<template>
  <div class="topic-inspiration">
    <!-- 折叠面板头部 -->
    <div class="panel-header" @click="togglePanel">
      <div class="header-left">
        <svg class="icon" :class="{ expanded: isExpanded }" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <polyline points="6 9 12 15 18 9"></polyline>
        </svg>
        <span class="header-title">💡 选题灵感</span>
        <span class="header-subtitle">AI 帮你挖掘爆款选题</span>
      </div>
      <button class="toggle-btn" type="button">
        {{ isExpanded ? '收起' : '展开' }}
      </button>
    </div>

    <!-- 折叠面板内容 -->
    <transition name="slide">
      <div v-show="isExpanded" class="panel-content">
        <!-- 快速选择 -->
        <div class="quick-select">
          <div class="form-row">
            <div class="form-group">
              <label>内容领域</label>
              <div class="input-with-custom">
                <select v-model="selectedField" class="form-select">
                  <option value="">请选择...</option>
                  <option value="护肤">护肤</option>
                  <option value="彩妆">彩妆</option>
                  <option value="穿搭">穿搭</option>
                  <option value="美食">美食</option>
                  <option value="健身">健身</option>
                  <option value="学习">学习</option>
                  <option value="职场">职场</option>
                  <option value="旅行">旅行</option>
                  <option value="家居">家居</option>
                  <option value="育儿">育儿</option>
                  <option value="数码">数码</option>
                  <option value="读书">读书</option>
                  <option value="custom">自定义...</option>
                </select>
                <input
                  v-if="selectedField === 'custom'"
                  v-model="customField"
                  type="text"
                  class="form-input custom-input"
                  placeholder="输入自定义领域"
                />
              </div>
            </div>

            <div class="form-group">
              <label>目标人群</label>
              <div class="input-with-custom">
                <select v-model="selectedAudience" class="form-select">
                  <option value="">请选择...</option>
                  <option value="学生党">学生党</option>
                  <option value="上班族">上班族</option>
                  <option value="宝妈">宝妈</option>
                  <option value="新手小白">新手小白</option>
                  <option value="精致女孩">精致女孩</option>
                  <option value="男生">男生</option>
                  <option value="中年人">中年人</option>
                  <option value="custom">自定义...</option>
                </select>
                <input
                  v-if="selectedAudience === 'custom'"
                  v-model="customAudience"
                  type="text"
                  class="form-input custom-input"
                  placeholder="输入自定义人群"
                />
              </div>
            </div>
          </div>
        </div>

        <!-- 分隔线 -->
        <div class="divider">
          <span>或者</span>
        </div>

        <!-- 自由描述 -->
        <div class="free-description">
          <label>自由描述你的内容方向</label>
          <textarea
            v-model="description"
            class="form-textarea"
            placeholder="例如：我想做大学生平价护肤相关的内容，主要分享平价好物和避坑指南..."
            rows="3"
          ></textarea>
        </div>

        <!-- 选题风格 -->
        <div class="style-selection">
          <label>选题风格</label>
          <div class="radio-group">
            <label class="radio-label">
              <input type="radio" v-model="style" value="conservative" />
              <span class="radio-text">
                <strong>保守稳健</strong>
                <small>经过验证的热门话题</small>
              </span>
            </label>
            <label class="radio-label">
              <input type="radio" v-model="style" value="creative" />
              <span class="radio-text">
                <strong>大胆创新</strong>
                <small>差异化角度</small>
              </span>
            </label>
          </div>
        </div>

        <!-- 生成按钮 -->
        <button
          class="generate-btn"
          :disabled="isGenerating || !hasInput"
          @click="handleGenerate"
        >
          <span v-if="isGenerating">生成中...</span>
          <span v-else>生成 10 个选题建议</span>
        </button>

        <!-- 错误提示 -->
        <div v-if="error" class="error-message">
          {{ error }}
        </div>

        <!-- 结果展示 -->
        <div v-if="topics.length > 0" class="results-section">
          <div class="results-header">
            <span class="results-title">💡 为你推荐 {{ topics.length }} 个爆款选题</span>
            <button class="regenerate-btn" @click="handleGenerate" :disabled="isGenerating">
              🔄 重新生成
            </button>
          </div>

          <div class="topics-list">
            <div
              v-for="(topic, index) in topics"
              :key="index"
              class="topic-card"
            >
              <div class="topic-header">
                <span class="topic-number">{{ index + 1 }}</span>
                <h4 class="topic-title">{{ topic.title }}</h4>
              </div>

              <div class="topic-meta">
                <span class="meta-tag hook-type">{{ topic.hook_type }}</span>
                <span class="meta-tag traffic" :class="getTrafficClass(topic.traffic_potential)">
                  {{ topic.traffic_potential }}
                </span>
                <span class="meta-tag difficulty" :class="getDifficultyClass(topic.difficulty)">
                  {{ topic.difficulty }}
                </span>
              </div>

              <p class="topic-info">
                <strong>目标：</strong>{{ topic.target_audience }} ·
                <strong>理由：</strong>{{ topic.reason }}
              </p>

              <button class="use-btn" @click="useTopic(topic.title)">
                ✓ 使用此选题
              </button>
            </div>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { generateTopics, type TopicSuggestion } from '@/api'

// 定义 emit
const emit = defineEmits<{
  selectTopic: [topic: string]
}>()

// 面板展开状态
const isExpanded = ref(false)

// 表单数据
const selectedField = ref('')
const customField = ref('')
const selectedAudience = ref('')
const customAudience = ref('')
const description = ref('')
const style = ref<'conservative' | 'creative'>('conservative')

// 生成状态
const isGenerating = ref(false)
const error = ref('')
const topics = ref<TopicSuggestion[]>([])

// 计算是否有输入
const hasInput = computed(() => {
  const hasQuickSelect = (selectedField.value && selectedField.value !== 'custom') ||
                         customField.value ||
                         (selectedAudience.value && selectedAudience.value !== 'custom') ||
                         customAudience.value
  const hasFreeDescription = description.value.trim().length > 0
  return hasQuickSelect || hasFreeDescription
})

// 切换面板
function togglePanel() {
  isExpanded.value = !isExpanded.value
}

// 生成选题
async function handleGenerate() {
  if (!hasInput.value) return

  isGenerating.value = true
  error.value = ''

  try {
    // 构建描述
    let finalDescription = description.value.trim()

    if (!finalDescription) {
      const field = selectedField.value === 'custom' ? customField.value : selectedField.value
      const audience = selectedAudience.value === 'custom' ? customAudience.value : selectedAudience.value

      if (field && audience) {
        finalDescription = `内容领域：${field}，目标人群：${audience}`
      } else if (field) {
        finalDescription = `内容领域：${field}`
      } else if (audience) {
        finalDescription = `目标人群：${audience}`
      }
    }

    const result = await generateTopics(finalDescription, style.value)

    if (result.success && result.topics) {
      topics.value = result.topics
    } else {
      error.value = result.error || '生成选题失败'
    }
  } catch (err: any) {
    error.value = err.message || '生成选题失败'
  } finally {
    isGenerating.value = false
  }
}

// 使用选题
function useTopic(topic: string) {
  emit('selectTopic', topic)
  // 收起面板
  isExpanded.value = false
}

// 流量潜力样式
function getTrafficClass(traffic: string) {
  if (traffic.includes('高')) return 'high'
  if (traffic.includes('中')) return 'medium'
  return 'low'
}

// 难度样式
function getDifficultyClass(difficulty: string) {
  if (difficulty === '易') return 'easy'
  if (difficulty === '中') return 'medium'
  return 'hard'
}
</script>

<style scoped>
.topic-inspiration {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-radius: 16px;
  border: 1px solid rgba(139, 92, 246, 0.1);
  margin-bottom: 24px;
  overflow: hidden;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  cursor: pointer;
  transition: background 0.2s;
}

.panel-header:hover {
  background: rgba(139, 92, 246, 0.05);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.icon {
  transition: transform 0.3s;
  color: #8b5cf6;
}

.icon.expanded {
  transform: rotate(180deg);
}

.header-title {
  font-size: 16px;
  font-weight: 600;
  color: #1f2937;
}

.header-subtitle {
  font-size: 13px;
  color: #6b7280;
}

.toggle-btn {
  padding: 6px 16px;
  background: transparent;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  font-size: 13px;
  color: #6b7280;
  cursor: pointer;
  transition: all 0.2s;
}

.toggle-btn:hover {
  background: #f9fafb;
  border-color: #8b5cf6;
  color: #8b5cf6;
}

.panel-content {
  padding: 0 20px 20px;
  border-top: 1px solid rgba(139, 92, 246, 0.1);
}

.slide-enter-active,
.slide-leave-active {
  transition: all 0.3s ease;
  max-height: 2000px;
}

.slide-enter-from,
.slide-leave-to {
  max-height: 0;
  opacity: 0;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-top: 16px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.form-group label {
  font-size: 13px;
  font-weight: 500;
  color: #374151;
}

.input-with-custom {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.form-select,
.form-input {
  padding: 10px 12px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  font-size: 14px;
  transition: all 0.2s;
}

.form-select:focus,
.form-input:focus {
  outline: none;
  border-color: #8b5cf6;
  box-shadow: 0 0 0 3px rgba(139, 92, 246, 0.1);
}

.divider {
  display: flex;
  align-items: center;
  margin: 20px 0;
  color: #9ca3af;
  font-size: 13px;
}

.divider::before,
.divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background: #e5e7eb;
}

.divider span {
  padding: 0 12px;
}

.free-description {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.free-description label {
  font-size: 13px;
  font-weight: 500;
  color: #374151;
}

.form-textarea {
  padding: 10px 12px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  font-size: 14px;
  font-family: inherit;
  resize: vertical;
  transition: all 0.2s;
}

.form-textarea:focus {
  outline: none;
  border-color: #8b5cf6;
  box-shadow: 0 0 0 3px rgba(139, 92, 246, 0.1);
}

.style-selection {
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.style-selection label {
  font-size: 13px;
  font-weight: 500;
  color: #374151;
}

.radio-group {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.radio-label {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.radio-label:hover {
  border-color: #8b5cf6;
  background: rgba(139, 92, 246, 0.05);
}

.radio-label input[type="radio"] {
  margin: 0;
}

.radio-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.radio-text strong {
  font-size: 14px;
  color: #1f2937;
}

.radio-text small {
  font-size: 12px;
  color: #6b7280;
}

.generate-btn {
  width: 100%;
  margin-top: 16px;
  padding: 12px;
  background: linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%);
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.generate-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(139, 92, 246, 0.3);
}

.generate-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.error-message {
  margin-top: 12px;
  padding: 10px 12px;
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 8px;
  color: #dc2626;
  font-size: 13px;
}

.results-section {
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #e5e7eb;
}

.results-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.results-title {
  font-size: 15px;
  font-weight: 600;
  color: #1f2937;
}

.regenerate-btn {
  padding: 6px 12px;
  background: transparent;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  font-size: 13px;
  color: #6b7280;
  cursor: pointer;
  transition: all 0.2s;
}

.regenerate-btn:hover:not(:disabled) {
  border-color: #8b5cf6;
  color: #8b5cf6;
}

.regenerate-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.topics-list {
  display: grid;
  gap: 12px;
  max-height: 500px;
  overflow-y: auto;
}

.topic-card {
  padding: 16px;
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  transition: all 0.2s;
}

.topic-card:hover {
  border-color: #8b5cf6;
  box-shadow: 0 2px 8px rgba(139, 92, 246, 0.1);
}

.topic-header {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 10px;
}

.topic-number {
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #8b5cf6;
  color: white;
  border-radius: 50%;
  font-size: 12px;
  font-weight: 600;
}

.topic-title {
  flex: 1;
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: #1f2937;
  line-height: 1.5;
}

.topic-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 10px;
}

.meta-tag {
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 500;
}

.meta-tag.hook-type {
  background: #ede9fe;
  color: #7c3aed;
}

.meta-tag.traffic.high {
  background: #dcfce7;
  color: #16a34a;
}

.meta-tag.traffic.medium {
  background: #fef3c7;
  color: #d97706;
}

.meta-tag.traffic.low {
  background: #f3f4f6;
  color: #6b7280;
}

.meta-tag.difficulty.easy {
  background: #dcfce7;
  color: #16a34a;
}

.meta-tag.difficulty.medium {
  background: #fef3c7;
  color: #d97706;
}

.meta-tag.difficulty.hard {
  background: #fee2e2;
  color: #dc2626;
}

.topic-info {
  margin: 0 0 12px 0;
  font-size: 12px;
  color: #6b7280;
  line-height: 1.6;
}

.topic-info strong {
  color: #374151;
}

.use-btn {
  width: 100%;
  padding: 8px;
  background: #8b5cf6;
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.use-btn:hover {
  background: #7c3aed;
}

@media (max-width: 768px) {
  .form-row,
  .radio-group {
    grid-template-columns: 1fr;
  }
}
</style>
