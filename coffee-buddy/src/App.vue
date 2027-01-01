<script setup>
import { ref, computed, nextTick, onMounted, onBeforeUnmount, watch } from 'vue'

const STORAGE_KEY = 'coffee_buddy_sessions_v1'

const MODES = [
  {
    id: 'project',
    label: 'Project Buddy',
    shortDesc: 'Ideas, steps & code help',
    placeholder: 'Tell me about your project or paste code...',
    starters: [
      'Help me break down my project into steps',
      'I am stuck on a bug — help me think through it',
    ],
  },
  {
    id: 'talk',
    label: 'Talk It Out',
    shortDesc: 'Vent or work through a problem',
    placeholder: "What's on your mind? I'm listening...",
    starters: [
      "I'm feeling overwhelmed and need to talk",
      'Help me think through a tough decision',
    ],
  },
  {
    id: 'paper',
    label: 'Fix My Paper',
    shortDesc: 'Proofread, clarify & polish drafts',
    placeholder: 'Paste a paragraph or draft to improve...',
    starters: [
      'Proofread this paragraph for grammar and flow',
      'Help me make my introduction clearer and stronger',
    ],
  },
  {
    id: 'time',
    label: 'Manage My Time',
    shortDesc: 'Prioritize tasks & plan your day',
    placeholder: 'List your tasks, deadlines & free hours...',
    starters: [
      'Build a calm study schedule for today',
      'Help me prioritize these upcoming deadlines',
    ],
  },
  {
    id: 'coffee',
    label: 'Coffee & Drinks',
    shortDesc: 'Match a drink to your mood',
    placeholder: 'How are you feeling & any health notes?',
    starters: [
      'Low-acid drink for late-night coding',
      'Something calm with little or no caffeine',
    ],
  },
]

const PRIMARY_MODES = MODES.slice(0, 4)
const COFFEE_MODE = MODES[4]
const getMode = (id) => MODES.find((m) => m.id === id) || null

const isMobile = () => window.matchMedia('(max-width: 700px)').matches
const sidebarOpen = ref(!isMobile())
const userInput = ref('')
const chatBox = ref(null)
const composerInput = ref(null)

// Sessions / History
const sessions = ref([])
const activeSessionId = ref(null)

const createSession = () => {
  const id = Date.now().toString()
  return {
    id,
    title: 'New chat',
    mode: '',
    customerName: '',
    messages: [],
    updatedAt: Date.now(),
  }
}

const activeSession = computed(() =>
  sessions.value.find((s) => s.id === activeSessionId.value) || null
)

onMounted(() => {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved) {
      const parsed = JSON.parse(saved)
      if (Array.isArray(parsed)) {
        sessions.value = parsed.filter((s) => Array.isArray(s.messages) && s.messages.length > 0)
      }
    }
  } catch {
    // ignore storage errors
  }
  startNewChat()
})

watch(
  sessions,
  (val) => {
    try {
      const nonEmpty = val.filter((s) => Array.isArray(s.messages) && s.messages.length > 0)
      localStorage.setItem(STORAGE_KEY, JSON.stringify(nonEmpty))
    } catch {
      // ignore storage errors
    }
  },
  { deep: true }
)

const startNewChat = () => {
  const fresh = createSession()
  sessions.value.unshift(fresh)
  activeSessionId.value = fresh.id
  userInput.value = ''
  if (isMobile()) sidebarOpen.value = false
}

const selectSession = (id) => {
  activeSessionId.value = id
  if (isMobile()) sidebarOpen.value = false
  scrollToBottom()
}

const deleteSession = (id) => {
  sessions.value = sessions.value.filter((s) => s.id !== id)
  if (activeSessionId.value === id) {
    if (sessions.value.length) {
      activeSessionId.value = sessions.value[0].id
    } else {
      startNewChat()
    }
  }
}

const activeMode = computed(() => getMode(activeSession.value?.mode))

const composerPlaceholder = computed(() =>
  activeMode.value?.placeholder || 'Ask about a project, paste a paper, plan your day, or just chat...'
)

const selectMode = (modeId) => {
  const session = activeSession.value
  if (!session) return
  session.mode = session.mode === modeId ? '' : modeId
  session.updatedAt = Date.now()
  nextTick(() => composerInput.value?.focus())
}

const clearMode = () => {
  const session = activeSession.value
  if (!session) return
  session.mode = ''
  session.updatedAt = Date.now()
}

const useStarter = (prompt) => {
  userInput.value = prompt
  nextTick(() => composerInput.value?.focus())
}

const isEmpty = computed(() => !activeSession.value?.messages.length)

const onEnter = (e) => {
  if (!e.isComposing) sendMessage()
}

const scrollToBottom = async () => {
  await nextTick()
  if (chatBox.value) chatBox.value.scrollTop = chatBox.value.scrollHeight
}

const addMessage = (session, sender, text) => {
  session.messages.push({ sender, text })
  session.updatedAt = Date.now()
  scrollToBottom()
}

const isLoading = ref(false)
const loadingSessionId = ref(null)
const typingState = ref(null) // { sessionId, index, text }
let typingFrame = null

const stopTyping = () => {
  if (typingFrame !== null) {
    cancelAnimationFrame(typingFrame)
    typingFrame = null
  }
  typingState.value = null
}

onBeforeUnmount(stopTyping)

const isTypingMessage = (index) => {
  const t = typingState.value
  return Boolean(t && t.sessionId === activeSession.value?.id && t.index === index)
}

const getMessageText = (msg, index) => {
  if (isTypingMessage(index)) return typingState.value.text
  return msg.text
}

const scrollIfNearBottom = () => {
  const el = chatBox.value
  if (!el) return
  if (el.scrollHeight - el.scrollTop - el.clientHeight < 120) {
    el.scrollTo({ top: el.scrollHeight, behavior: 'auto' })
  }
}

const typeBotMessage = (session, fullText) => {
  stopTyping()
  const index = session.messages.length
  addMessage(session, 'bot', fullText)

  if (!fullText || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    return
  }

  // Pace smoothly: gentle for short replies, brisk for long ones (~0.8s–3s)
  const charsPerSec = Math.min(220, Math.max(50, fullText.length / 2.2))
  let progress = 0
  let lastTime = performance.now()
  typingState.value = { sessionId: session.id, index, text: '' }

  const step = (now) => {
    if (!typingState.value || typingState.value.sessionId !== session.id) {
      stopTyping()
      return
    }
    const dt = Math.min(0.05, (now - lastTime) / 1000)
    lastTime = now
    progress = Math.min(fullText.length, progress + charsPerSec * dt)
    const count = Math.floor(progress)

    if (typingState.value.text.length !== count) {
      typingState.value.text = fullText.slice(0, count)
      nextTick(scrollIfNearBottom)
    }

    if (count < fullText.length) {
      typingFrame = requestAnimationFrame(step)
    } else {
      stopTyping()
    }
  }

  typingFrame = requestAnimationFrame(step)
}

const sendMessage = async (customText = null) => {
  const session = activeSession.value
  if (!session || isLoading.value) return

  const text = (customText ?? userInput.value).trim()
  if (!text) return
  userInput.value = ''
  stopTyping()

  // Capture a cup name for short name-like openings; otherwise make a clean chat title
  if (!session.messages.length) {
    const looksLikeName = !session.mode && text.length <= 24 && text.split(/\s+/).length <= 2 && !text.endsWith('?')
    if (looksLikeName && !session.customerName) {
      session.customerName = text
      session.title = `${text}'s chat`
    } else if (session.title === 'New chat') {
      session.title = text.length > 34 ? `${text.slice(0, 34).trim()}…` : text
    }
  }

  addMessage(session, 'user', text)
  isLoading.value = true
  loadingSessionId.value = session.id
  scrollToBottom()

  try {
    const res = await fetch('http://localhost:8000/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        customer_name: session.customerName,
        mode: session.mode || '',
        messages: session.messages,
      }),
    })

    if (!res.ok) throw new Error('Backend error')
    const data = await res.json()
    isLoading.value = false
    loadingSessionId.value = null
    typeBotMessage(session, data.reply ?? '')
  } catch (err) {
    isLoading.value = false
    loadingSessionId.value = null
    typeBotMessage(session, "Couldn't reach the Python server. Is uvicorn running on port 8000?")
  } finally {
    isLoading.value = false
    loadingSessionId.value = null
  }
}
</script>

<template>
  <div class="layout">
    <aside :class="['sidebar', { collapsed: !sidebarOpen }]">
      <div class="sidebar-top">
        <span v-if="sidebarOpen" class="brand-name">Coffee Buddy</span>
        <button class="icon-btn" title="Toggle sidebar" @click="sidebarOpen = !sidebarOpen">☰</button>
      </div>

      <button class="new-chat-btn" title="New chat" @click="startNewChat">
        <span class="plus">+</span>
        <span v-if="sidebarOpen">New chat</span>
      </button>

      <div v-if="sidebarOpen" class="history-section">
        <p class="history-label">Recents</p>
        <ul class="history-list">
          <li
            v-for="s in sessions"
            :key="s.id"
            :class="['history-item', { active: s.id === activeSessionId }]"
            @click="selectSession(s.id)"
          >
            <span class="history-title">{{ s.title }}</span>
            <button class="delete-btn" title="Delete chat" @click.stop="deleteSession(s.id)">×</button>
          </li>
        </ul>
      </div>
    </aside>

    <main :class="['main', { empty: isEmpty }]">
      <header class="topbar">
        <button class="icon-btn menu-btn" title="Open sidebar" @click="sidebarOpen = true">☰</button>
        <span v-if="!isEmpty" class="chat-title">{{ activeSession.title }}</span>
        <span v-if="!isEmpty && activeMode" class="mode-badge">{{ activeMode.label }}</span>
      </header>

      <div v-if="isEmpty" class="welcome">
        <h1 class="welcome-title"><svg class="mark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M4 10h13v4a6 6 0 0 1-6 6h-1a6 6 0 0 1-6-6zM17 11h1.5a2.5 2.5 0 0 1 0 5H16.6M8 3v3M12 3v3" />
          </svg> Hello, friend</h1>
        <p class="welcome-sub">Your helper for projects, papers, time management, or just talking things through.</p>
      </div>

      <div v-else ref="chatBox" class="chat-scroll">
        <div class="chat-container">
          <div
            v-for="(msg, i) in activeSession.messages"
            :key="i"
            :class="['msg-row', msg.sender]"
          >
            <div :class="['msg-content', msg.sender]">{{ getMessageText(msg, i) }}<span v-if="isTypingMessage(i)" class="typing-cursor" aria-hidden="true"></span></div>
          </div>

          <Transition name="thinking">
            <div
              v-if="isLoading && activeSession?.id === loadingSessionId"
              class="msg-row bot thinking-row"
              role="status"
              aria-live="polite"
            >
              <div class="thinking-indicator">
                <svg
                  class="thinking-cup"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <path d="M4 10h13v4a6 6 0 0 1-6 6h-1a6 6 0 0 1-6-6zM17 11h1.5a2.5 2.5 0 0 1 0 5H16.6" />
                  <path class="steam steam-1" d="M8 3v3" />
                  <path class="steam steam-2" d="M12 3v3" />
                </svg>
                <span class="thinking-text">Thinking</span>
                <span class="thinking-dots" aria-hidden="true">
                  <span></span><span></span><span></span>
                </span>
              </div>
            </div>
          </Transition>
        </div>
      </div>

      <div class="input-wrap">
        <form class="composer" @submit.prevent="sendMessage()">
          <textarea
            ref="composerInput"
            v-model="userInput"
            rows="1"
            :placeholder="composerPlaceholder"
            @keydown.enter.exact.prevent="onEnter"
          ></textarea>
          <div class="composer-bar">
            <div class="composer-meta">
              <button
                v-if="activeMode"
                type="button"
                class="active-mode-pill"
                :title="`Clear ${activeMode.label} mode`"
                @click="clearMode"
              >
                <span>{{ activeMode.label }}</span>
                <span aria-hidden="true">×</span>
              </button>
              <span v-else class="composer-label">Coffee Buddy · Gemini</span>
            </div>
            <button type="submit" class="send-btn" :disabled="!userInput.trim() || isLoading" title="Send">↑</button>
          </div>
        </form>

        <div v-if="isEmpty" class="feature-panel">
          <div class="feature-grid">
            <button
              v-for="mode in PRIMARY_MODES"
              :key="mode.id"
              type="button"
              :class="['feature-card', { selected: activeSession?.mode === mode.id }]"
              :aria-pressed="activeSession?.mode === mode.id"
              @click="selectMode(mode.id)"
            >
              <svg v-if="mode.id === 'project'" class="feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.7V16a1 1 0 0 0 1 1h6a1 1 0 0 0 1-1v-1.3A7 7 0 0 0 12 2z" />
              </svg>
              <svg v-else-if="mode.id === 'talk'" class="feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
              </svg>
              <svg v-else-if="mode.id === 'paper'" class="feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <path d="M14 2v6h6M8 13h8M8 17h5" />
              </svg>
              <svg v-else class="feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <circle cx="12" cy="12" r="9" />
                <path d="M12 7v5l3 2" />
              </svg>
              <span class="feature-copy">
                <span class="feature-title">{{ mode.label }}</span>
                <span class="feature-desc">{{ mode.shortDesc }}</span>
              </span>
            </button>
          </div>

          <div v-if="activeMode" class="chips starter-chips">
            <button
              v-for="starter in activeMode.starters"
              :key="starter"
              type="button"
              class="chip"
              @click="useStarter(starter)"
            >
              {{ starter }}
            </button>
          </div>

          <div class="coffee-row">
            <button
              type="button"
              :class="['chip coffee-chip', { selected: activeSession?.mode === COFFEE_MODE.id }]"
              :aria-pressed="activeSession?.mode === COFFEE_MODE.id"
              @click="selectMode(COFFEE_MODE.id)"
            >
              Need a drink suggestion? Try Coffee &amp; Drinks
            </button>
          </div>
        </div>

        <p class="hint">Chats are saved in this browser</p>
      </div>
    </main>
  </div>
</template>

<style>
html,
body,
#app {
  margin: 0;
  padding: 0;
  width: 100%;
  height: 100%;
  background: #faf9f5;
  color: #1f1e1d;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Inter, sans-serif;
  -webkit-font-smoothing: antialiased;
}
</style>

<style scoped>
.layout { position: fixed; inset: 0; display: flex; overflow: hidden; background: #faf9f5; text-align: left; }
button, textarea { font-family: inherit; }

/* Sidebar */
.sidebar { width: 260px; min-width: 260px; box-sizing: border-box; padding: 12px 10px; display: flex; flex-direction: column; background: #f5f4ee; border-right: 1px solid #e6e3da; }
.sidebar.collapsed { width: 56px; min-width: 56px; align-items: center; }
.sidebar-top { display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; }
.brand-name { padding-left: 8px; font-family: 'Source Serif 4', 'Iowan Old Style', Georgia, serif; font-size: 20px; font-weight: 600; }
.icon-btn { width: 36px; height: 36px; border: none; border-radius: 8px; background: transparent; color: #5e5d59; font-size: 17px; cursor: pointer; }
.icon-btn:hover { background: #e9e6dc; }
.new-chat-btn { display: flex; align-items: center; gap: 10px; padding: 6px 8px; margin-bottom: 20px; border: none; border-radius: 8px; background: transparent; color: #1f1e1d; font-size: 14px; cursor: pointer; }
.new-chat-btn:hover { background: #e9e6dc; }
.plus { width: 24px; height: 24px; border-radius: 50%; background: #c96442; color: #fff; font-size: 18px; line-height: 22px; text-align: center; flex-shrink: 0; }
.history-section { flex: 1; overflow-y: auto; }
.history-label { margin: 0 0 6px 8px; font-size: 12px; color: #87867f; }
.history-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 1px; }
.history-item { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 7px 8px; border-radius: 8px; font-size: 14px; cursor: pointer; }
.history-item:hover { background: #e9e6dc; }
.history-item.active { background: #e8e5da; }
.history-title { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.delete-btn { border: none; background: transparent; color: #87867f; font-size: 16px; line-height: 1; padding: 0 4px; cursor: pointer; opacity: 0; }
.history-item:hover .delete-btn, .delete-btn:focus-visible { opacity: 1; }

/* Main */
.main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.main.empty { justify-content: center; padding-bottom: 8vh; box-sizing: border-box; }
.topbar { height: 52px; flex-shrink: 0; display: flex; align-items: center; gap: 8px; padding: 0 16px; }
.main.empty .topbar { position: absolute; top: 0; }
.menu-btn { display: none; }
.chat-title { font-size: 14px; color: #3d3d3a; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* Welcome */
.welcome { text-align: center; padding: 0 20px 24px; }
.welcome-title { margin: 0 0 8px; font-family: 'Source Serif 4', 'Iowan Old Style', Georgia, serif; font-size: clamp(30px, 5vw, 42px); font-weight: 400; color: #3d3d3a; }
.mark { width: 0.95em; height: 0.95em; vertical-align: -0.1em; margin-right: 6px; color: #c96442; }
.welcome-sub { margin: 0; font-size: 16px; color: #87867f; }

/* Messages */
.chat-scroll { flex: 1; overflow-y: auto; padding: 12px 20px; scroll-behavior: smooth; }
.chat-container { max-width: 720px; margin: 0 auto; display: flex; flex-direction: column; gap: 22px; }
.msg-row { display: flex; animation: msg-in 0.28s cubic-bezier(0.22, 1, 0.36, 1) both; }
.msg-row.user { justify-content: flex-end; }
.msg-content { font-size: 16px; line-height: 1.65; white-space: pre-wrap; overflow-wrap: anywhere; }
.msg-content.user { max-width: 80%; padding: 10px 16px; border-radius: 16px; background: #f0eee6; }
.msg-content.bot { font-family: 'Source Serif 4', 'Iowan Old Style', Georgia, serif; font-size: 17px; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chip { padding: 7px 14px; border: 1px solid #dedbd0; border-radius: 10px; background: transparent; color: #3d3d3a; font-size: 13px; cursor: pointer; }
.chip:hover { background: #f0eee6; }

/* Thinking indicator */
.thinking-row { animation: none; }
.thinking-indicator { display: inline-flex; align-items: center; gap: 8px; padding: 2px 0; color: #87867f; font-family: 'Source Serif 4', 'Iowan Old Style', Georgia, serif; font-size: 17px; }
.thinking-cup { width: 19px; height: 19px; color: #c96442; flex-shrink: 0; animation: cup-breathe 2.2s ease-in-out infinite; }
.steam { animation: steam-rise 1.8s ease-in-out infinite; transform-origin: center bottom; }
.steam-2 { animation-delay: 0.45s; }
.thinking-text {
  background: linear-gradient(90deg, #87867f 0%, #87867f 35%, #c96442 50%, #87867f 65%, #87867f 100%);
  background-size: 240% 100%;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: shimmer 2.2s linear infinite;
}
.thinking-dots { display: inline-flex; align-items: center; gap: 3px; margin-left: -3px; transform: translateY(2px); }
.thinking-dots span { width: 4px; height: 4px; border-radius: 50%; background: #c96442; opacity: 0.35; animation: dot-pulse 1.4s ease-in-out infinite; }
.thinking-dots span:nth-child(2) { animation-delay: 0.2s; }
.thinking-dots span:nth-child(3) { animation-delay: 0.4s; }

/* Typing cursor */
.typing-cursor {
  display: inline-block;
  width: 6px;
  height: 1.05em;
  margin-left: 2px;
  vertical-align: -0.15em;
  border-radius: 3px;
  background: #c96442;
  opacity: 0.85;
  animation: cursor-blink 0.9s ease-in-out infinite;
}

.thinking-enter-active { transition: opacity 0.22s ease, transform 0.26s cubic-bezier(0.22, 1, 0.36, 1); }
.thinking-leave-active { transition: opacity 0.14s ease, transform 0.14s ease; }
.thinking-enter-from { opacity: 0; transform: translateY(6px); }
.thinking-leave-to { opacity: 0; transform: translateY(-2px); }

@keyframes msg-in {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes shimmer {
  0% { background-position: 120% 0; }
  100% { background-position: -120% 0; }
}
@keyframes steam-rise {
  0%, 100% { opacity: 0.35; transform: translateY(0); }
  50% { opacity: 1; transform: translateY(-1.6px); }
}
@keyframes cup-breathe {
  0%, 100% { opacity: 0.85; transform: scale(1); }
  50% { opacity: 1; transform: scale(1.04); }
}
@keyframes dot-pulse {
  0%, 80%, 100% { opacity: 0.28; transform: translateY(0); }
  40% { opacity: 0.95; transform: translateY(-2.5px); }
}
@keyframes cursor-blink {
  0%, 100% { opacity: 0.9; }
  50% { opacity: 0.2; }
}

@media (prefers-reduced-motion: reduce) {
  .chat-scroll { scroll-behavior: auto; }
  .msg-row, .thinking-cup, .steam, .thinking-text, .thinking-dots span, .typing-cursor { animation: none; }
  .thinking-text { color: #87867f; background: none; }
  .thinking-dots span { opacity: 0.7; }
}

/* Composer */
.input-wrap { flex-shrink: 0; padding: 8px 20px 12px; }
.composer { max-width: 720px; margin: 0 auto; padding: 14px 14px 10px 18px; background: #fff; border: 1px solid #e3e0d5; border-radius: 20px; box-shadow: 0 4px 20px rgba(31, 30, 29, 0.06); }
.composer:focus-within { border-color: #cbc7b9; }
.composer textarea { display: block; width: 100%; max-height: 160px; border: none; outline: none; resize: none; background: transparent; color: #1f1e1d; font-size: 16px; line-height: 1.5; field-sizing: content; }
.composer textarea::placeholder { color: #9c9a92; }
.composer-bar { display: flex; align-items: center; justify-content: space-between; margin-top: 10px; gap: 10px; }
.composer-meta { display: flex; align-items: center; gap: 8px; min-width: 0; }
.composer-label { font-size: 12px; color: #87867f; }
.mode-badge { flex-shrink: 0; padding: 2px 9px; border-radius: 999px; background: #f0eee6; color: #6e4537; font-size: 11.5px; font-weight: 500; border: 1px solid #e3ddd0; }
.active-mode-pill { display: inline-flex; align-items: center; gap: 6px; padding: 3px 10px; border-radius: 999px; border: 1px solid #e4c4b7; background: #fdf3ef; color: #a74e30; font-size: 12px; font-weight: 500; cursor: pointer; transition: background 0.15s ease; }
.active-mode-pill:hover { background: #f9e6df; }
.send-btn { width: 34px; height: 34px; border: none; border-radius: 9px; background: #c96442; color: #fff; font-size: 17px; cursor: pointer; }
.send-btn:hover:not(:disabled) { background: #b5573a; }
.send-btn:disabled { opacity: 0.4; cursor: default; }

/* Feature cards on welcome screen */
.feature-panel { max-width: 720px; margin: 14px auto 0; display: flex; flex-direction: column; gap: 12px; }
.feature-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.feature-card {
  display: flex;
  align-items: flex-start;
  gap: 11px;
  padding: 12px 14px;
  border: 1px solid #e4e1d7;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.72);
  color: #1f1e1d;
  text-align: left;
  cursor: pointer;
  transition: background 0.15s ease, border-color 0.15s ease, transform 0.15s ease;
}
.feature-card:hover { background: #f4f2eb; border-color: #d6d2c5; transform: translateY(-1px); }
.feature-card.selected { background: #fdf6f3; border-color: #c96442; box-shadow: 0 0 0 1px rgba(201, 100, 66, 0.18); }
.feature-icon { width: 19px; height: 19px; color: #c96442; flex-shrink: 0; margin-top: 2px; }
.feature-copy { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.feature-title { font-size: 13.5px; font-weight: 600; color: #2b2a27; }
.feature-desc { font-size: 12px; color: #7a7972; line-height: 1.35; }
.starter-chips { justify-content: center; }
.coffee-row { display: flex; justify-content: center; }
.coffee-chip { font-size: 12.5px; color: #6c6a63; }
.coffee-chip.selected { background: #fdf6f3; border-color: #c96442; color: #a74e30; }

.hint { margin: 10px 0 0; text-align: center; font-size: 11px; color: #9c9a92; }

/* Phones */
@media (max-width: 700px) {
  .sidebar { position: fixed; inset: 0 auto 0 0; z-index: 10; box-shadow: 0 0 30px rgba(0, 0, 0, 0.15); }
  .sidebar.collapsed { display: none; }
  .menu-btn { display: block; }
  .delete-btn { opacity: 1; }
  .feature-grid { grid-template-columns: 1fr; }
  .main.empty { overflow-y: auto; justify-content: flex-start; padding-top: 72px; padding-bottom: 24px; }
}
</style>