<template>
  <div class="automation-page">
    <h1 class="page-title">🤖 自动化工具</h1>

    <!-- 登录状态 -->
    <div class="card login-card" :class="{ 'logged-in': status.has_cookie }">
      <div class="card-header">
        <h2>小红书登录状态</h2>
      </div>
      <div class="card-body">
        <div class="status-info">
          <span class="status-label">Cookie 状态：</span>
          <span v-if="status.has_cookie" class="status-badge success">✅ 已保存</span>
          <span v-else class="status-badge error">❌ 未登录</span>
        </div>
        <div class="login-actions">
          <button class="btn primary" @click="checkLogin" :disabled="loading">
            {{ loading ? '等待登录...' : '打开浏览器登录' }}
          </button>
        </div>
        <div v-if="loginMessage" class="message" :class="{ success: loginSuccess, error: !loginSuccess }">
          {{ loginMessage }}
        </div>
      </div>
    </div>

    <!-- 一键发布 -->
    <div class="card publish-card">
      <div class="card-header">
        <h2>发布笔记到小红书</h2>
      </div>
      <div class="card-body">
        <div class="form-group">
          <label>选择历史记录</label>
          <select v-model="selectedRecordId" class="form-select">
            <option value="">-- 请选择 --</option>
            <option v-for="record in historyList" :key="record.id" :value="record.id">
              {{ record.topic?.slice(0, 40) }} ({{ record.id.slice(0, 8) }}...)
            </option>
          </select>
        </div>
        <div v-if="selectedRecord" class="record-preview">
          <p><strong>标题：</strong>{{ selectedRecord.content?.titles?.[0] || '未生成' }}</p>
          <p><strong>页数：</strong>{{ selectedRecord.pages?.length || 0 }}</p>
          <p><strong>标签：</strong>{{ selectedRecord.content?.tags?.join(', ') || '无' }}</p>
        </div>
        <div class="publish-actions">
          <button
            class="btn primary"
            @click="publishRecord"
            :disabled="!selectedRecordId || !status.has_cookie || publishing"
          >
            {{ publishing ? '发布中...' : '🚀 发布选中笔记' }}
          </button>
        </div>
        <div v-if="publishMessage" class="message" :class="{ success: publishSuccess, error: !publishSuccess }">
          {{ publishMessage }}
        </div>
      </div>
    </div>

    <!-- 自动回复 -->
    <div class="card reply-card">
      <div class="card-header">
        <h2>自动评论回复</h2>
      </div>
      <div class="card-body">
        <div class="status-info">
          <span class="status-label">运行状态：</span>
          <span v-if="replyStatus.running" class="status-badge success">🟢 运行中</span>
          <span v-else class="status-badge">⏸️ 已停止</span>
        </div>
        <div class="status-info">
          <span class="status-label">已回复评论：</span>
          <span class="value">{{ replyStatus.replied_count }}</span>
        </div>
        <div class="form-group">
          <label>轮询间隔（分钟）</label>
          <input type="number" v-model="replyInterval" class="form-input" min="5" max="120" />
        </div>
        <div class="reply-actions">
          <button
            v-if="!replyStatus.running"
            class="btn primary"
            @click="startReply"
            :disabled="!status.has_cookie || starting"
          >
            {{ starting ? '启动中...' : '▶️ 启动自动回复' }}
          </button>
          <button
            v-else
            class="btn danger"
            @click="stopReply"
            :disabled="stopping"
          >
            {{ stopping ? '停止中...' : '⏹️ 停止自动回复' }}
          </button>
        </div>
        <div v-if="replyMessage" class="message" :class="{ success: replySuccess, error: !replySuccess }">
          {{ replyMessage }}
        </div>
      </div>
    </div>

    <!-- 说明 -->
    <div class="card info-card">
      <div class="card-header">
        <h2>⚠️ 风险提示</h2>
      </div>
      <div class="card-body">
        <ul>
          <li>此功能使用 Playwright 模拟人工操作小红书网页版</li>
          <li>违反小红书社区规则可能导致账号受限或封禁</li>
          <li>请谨慎使用，风险由用户自行承担</li>
          <li>操作间隔加入了随机延迟，尽量模拟人工行为</li>
          <li>出错时会自动截图保存到 <code>automation/screenshots/</code> 便于排查问题</li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import axios from 'axios'

interface AutomationStatus {
  running: boolean
  replied_count: number
  interval_minutes: number
  has_cookie: boolean
}

interface HistoryRecord {
  id: string
  topic: string
  pages: any[]
  content?: {
    titles?: string[]
    copywriting?: string
    tags?: string[]
  }
}

const status = ref<AutomationStatus>({
  running: false,
  replied_count: 0,
  interval_minutes: 30,
  has_cookie: false
})

const replyStatus = ref({
  running: false,
  replied_count: 0
})

const replyInterval = ref(30)
const loading = ref(false)
const publishing = ref(false)
const starting = ref(false)
const stopping = ref(false)

let loginSuccess = ref(false)
let loginMessage = ref('')
let publishSuccess = ref(false)
let publishMessage = ref('')
let replySuccess = ref(false)
let replyMessage = ref('')

const selectedRecordId = ref('')
const historyList = ref<HistoryRecord[]>([])

const selectedRecord = computed(() => {
  return historyList.value.find(r => r.id === selectedRecordId.value)
})

const getStatus = async () => {
  try {
    const res = await axios.get('/api/automation/status')
    if (res.data.success) {
      status.value = res.data.data
      replyStatus.value.running = res.data.data.running
      replyStatus.value.replied_count = res.data.data.replied_count
    }
  } catch (error) {
    console.error('获取状态失败', error)
  }
}

const checkLogin = async () => {
  loading.value = true
  loginMessage.value = ''
  try {
    const res = await axios.get('/api/automation/login-check')
    loginSuccess.value = res.data.success && res.data.logged_in
    loginMessage.value = res.data.message
    await getStatus()
  } catch (error: any) {
    loginSuccess.value = false
    loginMessage.value = error.message
  } finally {
    loading.value = false
  }
}

const loadHistory = async () => {
  try {
    const res = await axios.get('/api/history/list')
    if (res.data.success) {
      historyList.value = res.data.data
    }
  } catch (error) {
    console.error('加载历史记录失败', error)
  }
}

const publishRecord = async () => {
  if (!selectedRecordId.value) return

  publishing.value = true
  publishMessage.value = ''
  try {
    const res = await axios.post('/api/automation/publish', {
      record_id: selectedRecordId.value
    })
    publishSuccess.value = res.data.success
    publishMessage.value = res.data.message
  } catch (error: any) {
    publishSuccess.value = false
    publishMessage.value = error.message
  } finally {
    publishing.value = false
  }
}

const startReply = async () => {
  starting.value = true
  replyMessage.value = ''
  try {
    const res = await axios.post('/api/automation/reply/start', {
      interval: replyInterval.value
    })
    replySuccess.value = res.data.success
    replyMessage.value = res.data.message
    if (res.data.success) {
      await getStatus()
    }
  } catch (error: any) {
    replySuccess.value = false
    replyMessage.value = error.message
  } finally {
    starting.value = false
  }
}

const stopReply = async () => {
  stopping.value = true
  replyMessage.value = ''
  try {
    const res = await axios.post('/api/automation/reply/stop')
    replySuccess.value = res.data.success
    replyMessage.value = res.data.message
    if (res.data.success) {
      await getStatus()
    }
  } catch (error: any) {
    replySuccess.value = false
    replyMessage.value = error.message
  } finally {
    stopping.value = false
  }
}

onMounted(async () => {
  await getStatus()
  await loadHistory()
})
</script>

<style scoped>
.automation-page {
  max-width: 900px;
  margin: 0 auto;
  padding: 20px;
}

.page-title {
  font-size: 28px;
  margin-bottom: 30px;
  color: var(--text-primary);
}

.card {
  background: var(--bg-card);
  border-radius: 12px;
  padding: 0;
  margin-bottom: 24px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  overflow: hidden;
}

.card-header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--border-color);
}

.card-header h2 {
  margin: 0;
  font-size: 18px;
  color: var(--text-primary);
}

.card-body {
  padding: 20px;
}

.status-info {
  display: flex;
  align-items: center;
  margin-bottom: 16px;
  gap: 12px;
}

.status-label {
  font-weight: 500;
  color: var(--text-secondary);
}

.status-badge {
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 14px;
  background: var(--bg-secondary);
  color: var(--text-secondary);
}

.status-badge.success {
  background: #e6f4ea;
  color: #10b981;
}

.status-badge.error {
  background: #fee2e2;
  color: #ef4444;
}

.value {
  font-weight: 500;
  color: var(--text-primary);
}

.form-group {
  margin-bottom: 16px;
}

.form-group label {
  display: block;
  margin-bottom: 8px;
  font-weight: 500;
  color: var(--text-secondary);
}

.form-input {
  width: 100%;
  max-width: 200px;
  padding: 10px 12px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  font-size: 14px;
  background: var(--bg-primary);
  color: var(--text-primary);
}

.form-select {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  font-size: 14px;
  background: var(--bg-primary);
  color: var(--text-primary);
}

.record-preview {
  padding: 12px;
  background: var(--bg-secondary);
  border-radius: 6px;
  margin: 12px 0;
}

.record-preview p {
  margin: 4px 0;
  font-size: 14px;
}

.login-actions,
.publish-actions,
.reply-actions {
  margin-top: 16px;
}

.btn {
  padding: 10px 24px;
  border: none;
  border-radius: 6px;
  font-size: 15px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn.primary {
  background: var(--primary-color);
  color: white;
}

.btn.primary:hover:not(:disabled) {
  background: var(--primary-color-dark);
}

.btn.danger {
  background: #ef4444;
  color: white;
}

.btn.danger:hover:not(:disabled) {
  background: #dc2626;
}

.message {
  margin-top: 16px;
  padding: 12px 16px;
  border-radius: 6px;
  font-size: 14px;
}

.message.success {
  background: #e6f4ea;
  color: #065f46;
}

.message.error {
  background: #fee2e2;
  color: #991b1b;
}

.info-card ul {
  margin: 0;
  padding-left: 20px;
}

.info-card li {
  margin-bottom: 8px;
  color: var(--text-secondary);
  line-height: 1.6;
}

.info-card code {
  background: var(--bg-secondary);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 13px;
}
</style>
