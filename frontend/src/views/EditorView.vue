<template>

<div class="grid">
  <section class="card input-card">
    <div class="card-head">
      <div>
        <div class="card-title">输入需求</div>
        <div class="card-subtitle">支持：文案优化 / 文生图 / 游戏机制设计，其他会返回“暂时无法处理”</div>
      </div>
      <div class="actions">
        <button class="btn ghost" @click="clearAll" :disabled="loading">清空</button>
        <button class="btn primary" @click="submit" :disabled="loading || !inputText.trim()">
          {{loading ? "AI处理中..." : "提交"}}
        </button>
      </div>
    </div>

    <textarea
      v-model="inputText"
      class="textarea"
      placeholder="示例：
1) 请润色以下规则：玩家每回合抽一张卡...
2) 请生成一张卡牌插画：蒸汽朋克猫盗贼，桌游卡牌风格...
3) 请重新设计这个游戏的回合结构，让前中后期节奏更清晰..."
    />

    <div v-if="error" class="alert error">
      {{error}}
    </div>

    <div class="hint">
      <span v-if="taskResult?.run_id">本次 Run ID：<code>{{taskResult.run_id}}</code></span>
    </div>
  </section>

  <section class="card output-card">
    <div class="card-head">
      <div>
        <div class="card-title">处理结果</div>
        <div class="card-subtitle">主策划会自动路由到文案 / 美术 / 机制设计师</div>
      </div>
      <div class="actions">
        <button class="btn ghost" @click="refreshLogs" :disabled="logsLoading">刷新历史</button>
      </div>
    </div>

    <div v-if="!taskResult" class="empty">
      还没有结果。提交一次需求后，这里会显示文本或图片。
    </div>

    <div v-else class="result">
      <div class="pill">
        <span class="pill-type">{{taskResult.task_type}}</span>
        <span class="pill-msg">{{taskResult.message}}</span>
      </div>

      <div v-if="taskResult.task_type === 'copy_edit' && taskResult.improved_text" class="block">
        <div class="block-title">优化后的文本</div>
        <pre class="pre">{{taskResult.improved_text}}</pre>
      </div>

      <div v-else-if="taskResult.task_type === 'image'" class="block">
        <div class="row">
          <div class="block-title">生成的图片</div>
          <div class="row-actions">
            <button class="btn ghost" :disabled="!taskResult.image_url" @click="openImage">新窗口打开</button>
            <button class="btn primary" :disabled="savingImg || !taskResult.image_url" @click="saveImage">
              {{savingImg ? "保存中..." : "保存图片"}}
            </button>
          </div>
        </div>

        <div v-if="taskResult.image_url" class="image-wrap">
          <img :src="taskResult.image_url" alt="generated" />
        </div>

        <details v-if="taskResult.image_prompt" class="details">
          <summary>查看生成提示词</summary>
          <pre class="pre">{{taskResult.image_prompt}}</pre>
        </details>
      </div>

      <div v-else-if="taskResult.task_type === 'mechanics' && taskResult.mechanics_text" class="block">
        <div class="block-title">机制设计建议</div>
        <pre class="pre">{{taskResult.mechanics_text}}</pre>
      </div>
    </div>

    <div class="divider"></div>

    <div class="card-title small">历史日志</div>
    <div class="card-subtitle">后端会把每次运行保存为 `backend/logs/&lt;run_id&gt;.json`</div>

    <div v-if="logsLoading" class="empty">加载中...</div>
    <div v-else-if="logs.length === 0" class="empty">暂无历史记录</div>
    <div v-else class="logs">
      <button
        v-for="it in logs"
        :key="it.run_id"
        class="log-item"
        @click="loadLog(it.run_id)"
      >
        <div class="log-id">{{it.run_id}}</div>
        <div class="log-meta">{{it.mtime}} · {{formatSize(it.size)}}</div>
      </button>
    </div>

    <details v-if="selectedLog" class="details">
      <summary>查看选中日志详情（JSON）</summary>
      <pre class="pre">{{selectedLog}}</pre>
    </details>
  </section>
</div>

</template>

<script setup>

import {ref, onMounted} from "vue"
import {submitTask, listLogs, getLog} from "../services/api"

const inputText = ref("")
const taskResult = ref(null)
const loading = ref(false)
const error = ref("")
const savingImg = ref(false)

const logs = ref([])
const logsLoading = ref(false)
const selectedLog = ref("")

async function submit(){

if(!inputText.value){
error.value="请输入文本"
return
}

loading.value=true
error.value=""
taskResult.value=null
selectedLog.value=""

try{

const res = await submitTask(inputText.value)

taskResult.value = res
await refreshLogs()

}catch(e){

error.value="请求失败，请检查后端是否启动"

}

loading.value=false

}

function clearAll(){
  inputText.value = ""
  taskResult.value = null
  selectedLog.value = ""
  error.value = ""
}

function openImage(){
  if(taskResult.value?.image_url){
    window.open(taskResult.value.image_url, "_blank")
  }
}

async function saveImage(){
  if(!taskResult.value?.image_url) return
  savingImg.value = true
  error.value = ""
  try{
    const url = taskResult.value.image_url
    const resp = await fetch(url)
    if(!resp.ok) throw new Error("下载失败")
    const blob = await resp.blob()
    const objectUrl = URL.createObjectURL(blob)
    const a = document.createElement("a")
    const rid = taskResult.value.run_id || "image"
    a.href = objectUrl
    a.download = `doubao_${rid}.png`
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(objectUrl)
  }catch(e){
    error.value = "保存图片失败（可能是跨域或链接不可直接下载）。可用“新窗口打开”后另存。"
  }
  savingImg.value = false
}

function formatSize(n){
  if(n < 1024) return `${n} B`
  if(n < 1024*1024) return `${(n/1024).toFixed(1)} KB`
  return `${(n/1024/1024).toFixed(1)} MB`
}

async function refreshLogs(){
  logsLoading.value = true
  try{
    const res = await listLogs(30)
    logs.value = res.items || []
  }catch(e){
    // 不阻塞主流程
  }
  logsLoading.value = false
}

async function loadLog(runId){
  selectedLog.value = ""
  try{
    const data = await getLog(runId)
    selectedLog.value = JSON.stringify(data, null, 2)
  }catch(e){
    selectedLog.value = "读取失败"
  }
}

onMounted(() => {
  refreshLogs()
})

</script>

<style>

.grid{
  display:grid;
  grid-template-columns: 0.9fr 1.1fr;
  gap: 16px;
  align-items:start;
}

@media (max-width: 980px){
  .grid{
    grid-template-columns: 1fr;
  }
}

.card{
  background: rgba(255,255,255,0.8);
  border: 1px solid rgba(15,23,42,0.08);
  box-shadow: 0 10px 30px rgba(15,23,42,0.06);
  border-radius: 14px;
  padding: 16px;
  backdrop-filter: blur(10px);
}

.card-head{
  display:flex;
  align-items:flex-start;
  justify-content:space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.card-title{
  font-weight: 800;
  letter-spacing: 0.2px;
}
.card-title.small{
  font-weight: 800;
  font-size: 14px;
  margin-top: 2px;
}
.card-subtitle{
  color: rgba(15,23,42,0.65);
  font-size: 12px;
  margin-top: 4px;
}

.actions{
  display:flex;
  gap: 10px;
}

.btn{
  border-radius: 10px;
  padding: 10px 12px;
  font-size: 14px;
  border: 1px solid rgba(15,23,42,0.12);
  background: rgba(255,255,255,0.9);
  cursor:pointer;
}
.btn:disabled{
  opacity: 0.6;
  cursor:not-allowed;
}
.btn.primary{
  border: 1px solid rgba(99,102,241,0.35);
  background: linear-gradient(135deg, rgba(99,102,241,0.95), rgba(34,211,238,0.95));
  color: white;
}
.btn.ghost{
  background: rgba(255,255,255,0.65);
}

.textarea{
  width:100%;
  height: 240px;
  resize: vertical;
  padding: 12px 12px;
  font-size: 14px;
  line-height: 1.5;
  border-radius: 12px;
  border: 0.5px solid rgba(15,23,42,0.18);
  background: rgba(255,255,255,0.85);
  outline: none;
  box-sizing: border-box;
}
.textarea:focus{
  border-color: rgba(99,102,241,0.55);
  box-shadow: 0 0 0 2px rgba(99,102,241,0.12);
}

.alert{
  margin-top: 10px;
  padding: 10px 12px;
  border-radius: 12px;
  font-size: 13px;
}
.alert.error{
  background: rgba(239,68,68,0.08);
  border: 1px solid rgba(239,68,68,0.22);
  color: rgba(127,29,29,0.95);
}

.hint{
  margin-top: 10px;
  color: rgba(15,23,42,0.65);
  font-size: 12px;
}
code{
  background: rgba(15,23,42,0.06);
  padding: 2px 6px;
  border-radius: 8px;
}

.empty{
  padding: 14px 12px;
  color: rgba(15,23,42,0.65);
  font-size: 13px;
  background: rgba(15,23,42,0.03);
  border: 1px dashed rgba(15,23,42,0.12);
  border-radius: 12px;
}

.pill{
  display:flex;
  align-items:center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 12px;
  background: rgba(15,23,42,0.04);
  border: 1px solid rgba(15,23,42,0.08);
}

.pill-type{
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 999px;
  background: rgba(99,102,241,0.12);
  border: 1px solid rgba(99,102,241,0.22);
  color: rgba(67,56,202,1);
}
.pill-msg{
  font-size: 13px;
}

.block{
  margin-top: 12px;
}
.block-title{
  font-weight: 800;
  font-size: 13px;
  margin-bottom: 8px;
}

.row{
  display:flex;
  align-items:center;
  justify-content:space-between;
  gap: 10px;
}
.row-actions{
  display:flex;
  gap: 10px;
}

.image-wrap{
  margin-top: 10px;
  border-radius: 12px;
  overflow:hidden;
  border: 1px solid rgba(15,23,42,0.08);
}

.image-wrap img{
  max-width: 100%;
  display:block;
}

.details{
  margin-top: 12px;
}

.pre{
  white-space:pre-wrap;
  font-size: 13px;
  line-height: 1.55;
  background: rgba(15,23,42,0.03);
  border: 1px solid rgba(15,23,42,0.08);
  border-radius: 12px;
  padding: 12px;
  overflow:auto;
}

.divider{
  margin: 14px 0;
  height: 1px;
  background: rgba(15,23,42,0.08);
}

.logs{
  margin-top: 10px;
  display:flex;
  flex-direction:column;
  gap: 8px;
  max-height: 260px;
  overflow:auto;
  padding-right: 4px;
}
.log-item{
  text-align:left;
  border-radius: 12px;
  padding: 10px 12px;
  border: 1px solid rgba(15,23,42,0.08);
  background: rgba(255,255,255,0.7);
  cursor:pointer;
}
.log-item:hover{
  border-color: rgba(99,102,241,0.35);
}
.log-id{
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
  font-size: 12px;
  color: rgba(15,23,42,0.85);
}
.log-meta{
  margin-top: 4px;
  font-size: 12px;
  color: rgba(15,23,42,0.6);
}

</style>
