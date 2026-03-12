<template>
  <div class="playtest-page">
    <div class="layout">
      <div class="main">
        <section class="card control-card">
          <div class="card-head">
            <div>
              <div class="card-title">揭幕战 · 游戏测试</div>
              <div class="card-subtitle">两名测试玩家（随机 persona）对局，每回合流式展示执行与想法；结束后输出评分与体验分析师总结</div>
            </div>
            <div class="actions">
              <button
                class="btn primary"
                :disabled="running || streaming"
                @click="startGame"
              >
                {{ running ? "对局进行中…" : streaming ? "接收中…" : "开始一局游戏测试" }}
              </button>
            </div>
          </div>
          <div v-if="runId" class="hint">
            本局 Run ID：<code>{{ runId }}</code>
            <span v-if="replayMode" class="replay-tag">回放</span>
          </div>
          <div v-if="streamError" class="alert alert-error">
            <strong>运行错误</strong>
            <p>{{ streamError }}</p>
            <details v-if="streamErrorDetail">
              <summary>详情</summary>
              <pre class="error-detail">{{ streamErrorDetail }}</pre>
            </details>
          </div>
        </section>

        <section class="card stream-card">
          <div class="card-head">
            <div class="card-title">{{ replayMode ? '对局回放' : '回合流式日志' }}</div>
            <div class="card-subtitle">按回合展示裁判汇报与玩家想法</div>
          </div>
          <div v-if="events.length === 0 && !streaming && !running && !streamError" class="empty">
            点击「开始一局游戏测试」后，这里将按回合流式显示对局过程；或从右侧历史列表选择一局回放。
          </div>
          <div v-else class="events-list">
            <template v-for="(ev, eIdx) in events" :key="eIdx">
              <div v-if="ev.kind === 'round_start'" class="round-title">
                第 {{ ev.round ?? 0 }} 回合
              </div>
              <div :class="['event', `event-${ev.kind}`]">
                <template v-if="ev.kind === 'game_start'">
                  <span class="event-icon">▶</span>
                  <span class="event-msg">{{ ev.message }}</span>
                </template>
                <template v-else-if="ev.kind === 'round_start'">
                  <span class="event-icon">🔄</span>
                  <span class="event-msg">{{ ev.message }}</span>
                </template>
                <template v-else-if="ev.kind === 'draw'">
                  <span class="event-icon">🃏</span>
                  <span class="event-msg">{{ ev.message }}</span>
                </template>
                <template v-else-if="ev.kind === 'player_thought'">
                  <span class="event-icon">💭</span>
                  <span class="event-player">{{ ev.player_id }}</span>
                  <span class="event-phase">（{{ phaseLabel(ev.phase) }}）</span>
                  <span class="event-thought">{{ ev.thought || ev.message }}</span>
                </template>
                <template v-else-if="ev.kind === 'show'">
                  <span class="event-icon">👁</span>
                  <span class="event-msg">{{ ev.message }}</span>
                </template>
                <template v-else-if="ev.kind === 'discard'">
                  <span class="event-icon">🗑</span>
                  <span class="event-msg">{{ ev.message }}</span>
                </template>
                <template v-else-if="ev.kind === 'play'">
                  <span class="event-icon">⚔</span>
                  <span class="event-msg">{{ ev.message }}</span>
                </template>
                <template v-else-if="ev.kind === 'battle'">
                  <span class="event-icon">💥</span>
                  <span class="event-msg">{{ ev.message }}</span>
                </template>
                <template v-else-if="ev.kind === 'round_end'">
                  <span class="event-icon">✓</span>
                  <span class="event-msg">{{ ev.message }}</span>
                </template>
                <template v-else-if="ev.kind === 'game_over'">
                  <span class="event-icon">🏁</span>
                  <span class="event-msg">{{ ev.message }}</span>
                </template>
                <template v-else-if="ev.kind === 'win_speech'">
                  <span class="event-icon">🎤</span>
                  <span class="event-player">{{ ev.player_id }} 获胜感言</span>
                  <p class="event-body">{{ ev.message }}</p>
                </template>
                <template v-else-if="ev.kind === 'interact'">
                  <span class="event-icon">💬</span>
                  <span class="event-msg">{{ ev.from_id }} → {{ ev.to_id }}：{{ ev.message }}</span>
                </template>
                <template v-else-if="ev.kind === 'player_report'">
                  <div class="event-report">
                    <span class="event-icon">📋</span>
                    <span class="event-player">{{ ev.player_id }} 体验报告</span>
                    <pre class="event-body pre">{{ ev.report }}</pre>
                  </div>
                </template>
                <template v-else-if="ev.kind === 'analyst_summary'">
                  <div class="event-analyst">
                    <span class="event-icon">📊</span>
                    <span class="event-player">体验分析师总结</span>
                    <pre class="event-body pre">{{ ev.message }}</pre>
                  </div>
                </template>
                <template v-else-if="ev.kind === 'error'">
                  <div class="event-error">
                    <span class="event-icon">⚠️</span>
                    <span class="event-player">运行错误</span>
                    <p class="event-body">{{ ev.message }}</p>
                    <details v-if="ev.detail">
                      <summary>堆栈详情</summary>
                      <pre class="error-detail">{{ ev.detail }}</pre>
                    </details>
                  </div>
                </template>
                <template v-else>
                  <span class="event-msg">{{ ev.message || JSON.stringify(ev) }}</span>
                </template>
              </div>
            </template>
          </div>
          <div v-if="streamEnded && !replayMode" class="stream-ended">
            流式输出已结束。
          </div>
        </section>
      </div>

      <aside class="sidebar">
        <section class="history-card card">
          <div class="card-head">
            <div class="card-title">历史对局</div>
            <button class="btn ghost small" @click="loadHistory" :disabled="historyLoading">刷新</button>
          </div>
          <div v-if="historyLoading" class="empty small">加载中…</div>
          <div v-else-if="historyItems.length === 0" class="empty small">暂无历史记录</div>
          <ul v-else class="history-list">
            <li
              v-for="it in historyItems"
              :key="it.run_id"
              :class="['history-item', { active: replayRunId === it.run_id }]"
              @click="replay(it.run_id)"
            >
              <span class="history-id">{{ it.run_id.slice(0, 8) }}…</span>
              <span class="history-meta">{{ it.mtime }}</span>
            </li>
          </ul>
        </section>

        <section class="rules-card card">
          <div class="card-head">
            <div class="card-title">规则说明书：揭幕战</div>
          </div>
          <div class="rules-body">
            <p><strong>一、基本信息</strong></p>
            <p>人数：2 人对战。每名玩家起始 5 点血量，先把对手血量打到 0 的一方获胜。</p>

            <p><strong>二、兵马牌与克制关系（必记）</strong></p>
            <ul>
              <li>类型：骑兵、弓兵、枪兵。等级：1 / 2 / 3 级，同类型时数字越大越强。</li>
              <li><strong>弓兵牌克制关系（易混，请细看）</strong>：
                <ul>
                  <li>骑兵 克 弓兵：骑兵打弓兵时，骑兵赢，弓兵方掉 1 血。</li>
                  <li>弓兵 克 枪兵：弓兵打枪兵时，弓兵赢，枪兵方掉 1 血。</li>
                  <li>枪兵 克 骑兵：枪兵打骑兵时，枪兵赢，骑兵方掉 1 血。</li>
                </ul>
                口诀：骑克弓、弓克枪、枪克骑。
              </li>
              <li>同类型对决只比等级，如骑兵3 &gt; 骑兵2 &gt; 骑兵1。</li>
            </ul>

            <p><strong>三、平局与血量变化（明确数值）</strong></p>
            <ul>
              <li>平局：双方出的牌类型与等级完全相同（如骑兵1 vs 骑兵1）时，本回合判定为平局。</li>
              <li>平局时<strong>双方血量变化均为 0</strong>（你 -0，对手 -0），无任何人掉血。</li>
              <li>非平局：败方本回合血量 -1，胜方血量不变；结算后会显示当前双方血量。</li>
            </ul>

            <p><strong>四、手牌与出战牌展示</strong></p>
            <ul>
              <li>每回合抽到的 2 张牌都会加入你的手牌；你从中选 1 张「展示」给对手看，展示仅公开信息，不弃牌。</li>
              <li>手牌列表以编号 1、2、3… 显示，决策时只能从该列表中选择；出战牌即你本回合打出的那一张，结算后进入弃牌堆。</li>
            </ul>

            <p><strong>五、牌库与弃牌堆</strong></p>
            <ul>
              <li>总计 60 张：三种兵种各 20 张（1 级 10 张、2 级 5 张、3 级 5 张）。手牌上限 5 张。</li>
              <li>用过的出战牌进入弃牌堆；牌库抽空时，弃牌堆洗匀后作为新牌库，保证对局流畅。</li>
            </ul>

            <p><strong>六、回合流程（从你的视角）</strong></p>
            <ol>
              <li>抽 2 张 → 2 张都进手牌。</li>
              <li>从这 2 张中选 1 张展示给对手（2 张仍都在你手牌中）。</li>
              <li>若手牌 &gt; 5 张，从手牌中弃 1 张至弃牌堆，直至手牌 ≤ 5 张。</li>
              <li>从手牌选 1 张出战，与对手本回合出战牌结算（胜/负/平，血量变化见上）。</li>
              <li>本回合用过的出战牌进入弃牌堆。</li>
            </ol>

            <p><strong>七、牌组分析与策略（降低学习成本）</strong></p>
            <ul>
              <li>决策时系统会提供：我方血量、对手血量、当前手牌列表、对手本回合展示的牌、对手本局已出过的牌。</li>
              <li>建议先看清「手上具体有哪些牌」和「对手展示/出过什么」，再结合骑克弓、弓克枪、枪克骑判断哪张胜率更高，最后做出选择。</li>
            </ul>

            <p><strong>八、游戏结束</strong></p>
            <p>当任意一方血量降至 0 时游戏结束，另一方获胜；获胜者可发表简短感言。</p>

            <p><strong>九、测试玩家与体验说明</strong></p>
            <ul>
              <li>两名测试玩家由系统分配不同 persona，决策时会结合上述信息进行思考。</li>
              <li>左侧流式日志中会展示每位玩家的思考内容（手牌、对手情况、胜率判断等），便于观察对局与规则理解。</li>
            </ul>
          </div>
        </section>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue"
import {
  playtestStart,
  playtestStreamUrl,
  playtestListLogs,
  playtestSession,
  type PlaytestEvent,
  type PlaytestLogItem,
} from "../services/api"

const runId = ref("")
const running = ref(false)
const streaming = ref(false)
const streamEnded = ref(false)
const replayMode = ref(false)
const replayRunId = ref("")
const events = ref<PlaytestEvent[]>([])
const historyItems = ref<PlaytestLogItem[]>([])
const historyLoading = ref(false)
const streamError = ref("")
const streamErrorDetail = ref("")

function phaseLabel(phase?: string) {
  const m: Record<string, string> = {
    show: "展示选牌",
    discard: "弃牌",
    play: "出牌",
  }
  return phase ? m[phase] || phase : ""
}

async function loadHistory() {
  historyLoading.value = true
  try {
    const res = await playtestListLogs(30)
    historyItems.value = res.items || []
  } catch (_) {
    historyItems.value = []
  }
  historyLoading.value = false
}

async function replay(rid: string) {
  streamError.value = ""
  streamErrorDetail.value = ""
  replayMode.value = true
  replayRunId.value = rid
  runId.value = rid
  streamEnded.value = false
  events.value = []
  try {
    const session = await playtestSession(rid)
    events.value = session.events || []
  } catch (e) {
    console.error(e)
    events.value = [{ kind: "error", message: "加载回放失败" }]
  }
}

async function startGame() {
  if (running.value || streaming.value) return
  replayMode.value = false
  replayRunId.value = ""
  runId.value = ""
  events.value = []
  streamEnded.value = false
  streamError.value = ""
  streamErrorDetail.value = ""
  running.value = true
  try {
    const res = await playtestStart()
    runId.value = res.run_id
    streaming.value = true
    const url = playtestStreamUrl(res.run_id)
    const es = new EventSource(url)
    es.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data)
        if (data.kind === "stream_end") {
          streamEnded.value = true
          es.close()
          streaming.value = false
          running.value = false
          loadHistory()
          return
        }
        if (data.kind === "error") {
          streamError.value = data.message || "未知错误"
          streamErrorDetail.value = data.detail || ""
        }
        events.value = [...events.value, data]
      } catch (_) {}
    }
    es.onerror = () => {
      if (!streamError.value) {
        streamError.value = "连接中断或服务器错误，请检查后端是否正常运行。"
      }
      es.close()
      streaming.value = false
      running.value = false
    }
  } catch (err) {
    running.value = false
    const msg = err instanceof Error ? err.message : String(err)
    streamError.value = "发起测试失败：" + msg
    console.error(err)
  }
}

onMounted(() => {
  loadHistory()
})
</script>

<style scoped>
.playtest-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.layout {
  display: grid;
  grid-template-columns: 1fr 280px;
  gap: 16px;
  align-items: start;
}
@media (max-width: 900px) {
  .layout {
    grid-template-columns: 1fr;
  }
}
.main {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.sidebar {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.card {
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 14px;
  padding: 16px;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.06);
}
.control-card,
.stream-card {
  flex: 1;
}
.card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}
.card-title {
  font-weight: 800;
  letter-spacing: 0.2px;
}
.card-subtitle {
  color: rgba(15, 23, 42, 0.65);
  font-size: 12px;
  margin-top: 4px;
}
.actions {
  display: flex;
  gap: 10px;
}
.btn {
  border-radius: 10px;
  padding: 10px 16px;
  font-size: 14px;
  border: 1px solid rgba(15, 23, 42, 0.12);
  background: rgba(255, 255, 255, 0.9);
  cursor: pointer;
}
.btn.small {
  padding: 6px 10px;
  font-size: 12px;
}
.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.btn.primary {
  border: 1px solid rgba(99, 102, 241, 0.35);
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.95), rgba(34, 211, 238, 0.95));
  color: white;
}
.btn.ghost {
  background: rgba(255, 255, 255, 0.65);
}
.hint {
  margin-top: 10px;
  color: rgba(15, 23, 42, 0.65);
  font-size: 12px;
}
.replay-tag {
  margin-left: 8px;
  padding: 2px 8px;
  font-size: 11px;
  background: rgba(99, 102, 241, 0.15);
  border-radius: 999px;
  color: rgba(67, 56, 202, 1);
}
code {
  background: rgba(15, 23, 42, 0.06);
  padding: 2px 6px;
  border-radius: 6px;
}
.empty {
  padding: 14px 12px;
  color: rgba(15, 23, 42, 0.65);
  font-size: 13px;
  background: rgba(15, 23, 42, 0.03);
  border: 1px dashed rgba(15, 23, 42, 0.12);
  border-radius: 12px;
}
.empty.small {
  padding: 10px;
  font-size: 12px;
}
.events-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 65vh;
  overflow-y: auto;
}
.round-title {
  font-weight: 700;
  font-size: 14px;
  margin-top: 12px;
  margin-bottom: 4px;
  color: rgba(99, 102, 241, 0.95);
}
.round-title:first-child {
  margin-top: 0;
}
.event {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 6px;
  font-size: 13px;
  line-height: 1.45;
}
.event-icon {
  flex-shrink: 0;
}
.event-msg,
.event-thought {
  color: rgba(15, 23, 42, 0.9);
}
.event-player {
  font-weight: 600;
  color: rgba(67, 56, 202, 0.95);
}
.event-phase {
  color: rgba(15, 23, 42, 0.6);
  font-size: 12px;
}
.event-body {
  margin: 6px 0 0 0;
  white-space: pre-wrap;
  font-size: 12px;
  color: rgba(15, 23, 42, 0.85);
}
.event-body.pre {
  background: rgba(15, 23, 42, 0.04);
  padding: 10px;
  border-radius: 8px;
  max-height: 200px;
  overflow: auto;
}
.event-report,
.event-analyst {
  width: 100%;
  margin-top: 8px;
}
.stream-ended {
  margin-top: 12px;
  padding: 10px 12px;
  font-size: 13px;
  color: rgba(15, 23, 42, 0.6);
  background: rgba(34, 197, 94, 0.08);
  border-radius: 10px;
}
.alert {
  margin-top: 12px;
  padding: 12px 14px;
  border-radius: 12px;
  font-size: 13px;
}
.alert-error {
  background: rgba(239, 68, 68, 0.1);
  border: 1px solid rgba(239, 68, 68, 0.3);
  color: rgba(127, 29, 29, 0.95);
}
.alert-error strong { display: block; margin-bottom: 6px; }
.alert-error p { margin: 0 0 8px 0; }
.alert-error details { margin-top: 8px; font-size: 12px; }
.error-detail {
  margin: 8px 0 0 0;
  padding: 10px;
  font-size: 11px;
  white-space: pre-wrap;
  word-break: break-all;
  background: rgba(0,0,0,0.06);
  border-radius: 8px;
  max-height: 180px;
  overflow: auto;
}
.event-error {
  width: 100%;
  padding: 12px;
  margin-top: 8px;
  border-radius: 12px;
  background: rgba(239, 68, 68, 0.08);
  border: 1px solid rgba(239, 68, 68, 0.25);
  color: rgba(127, 29, 29, 0.95);
}
.event-error .event-body { margin: 6px 0 0 0; }
.event-error details { margin-top: 8px; }
.event-error .error-detail { margin-top: 6px; }

.history-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 50vh;
  overflow-y: auto;
}
.history-item {
  padding: 10px 12px;
  border-radius: 10px;
  border: 1px solid rgba(15, 23, 42, 0.1);
  background: rgba(255, 255, 255, 0.7);
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.history-item:hover {
  border-color: rgba(99, 102, 241, 0.35);
  background: rgba(99, 102, 241, 0.06);
}
.history-item.active {
  border-color: rgba(99, 102, 241, 0.5);
  background: rgba(99, 102, 241, 0.1);
}
.history-id {
  font-family: ui-monospace, monospace;
  font-size: 12px;
  color: rgba(15, 23, 42, 0.9);
}
.history-meta {
  font-size: 11px;
  color: rgba(15, 23, 42, 0.55);
}
</style>
