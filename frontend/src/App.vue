<template>

<div class="page">
  <header class="header">
    <div class="brand">
      <div class="logo">🎲</div>
      <div>
        <div class="title">桌游策划工作台</div>
        <div class="subtitle">主策划路由 · 文案优化 · 游戏机制 · 美术文生图 · 游戏测试</div>
      </div>
    </div>
    <nav class="nav">
      <button
        :class="['nav-btn', { active: tab === 'editor' }]"
        @click="tab = 'editor'"
      >策划工作台</button>
      <button
        :class="['nav-btn', { active: tab === 'playtest' }]"
        @click="tab = 'playtest'"
      >游戏测试</button>
    </nav>
  </header>

  <main class="container">
    <EditorView v-show="tab === 'editor'"/>
    <PlaytestView v-show="tab === 'playtest'"/>
  </main>
</div>

</template>

<script setup>

import { ref } from "vue"
import EditorView from "./views/EditorView.vue"
import PlaytestView from "./views/PlaytestView.vue"

const tab = ref("editor")

</script>

<style>

body{
margin:0;
font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial;
background: radial-gradient(1200px 600px at 10% 0%, #eef2ff 0%, transparent 60%),
            radial-gradient(900px 500px at 90% 10%, #ecfeff 0%, transparent 55%),
            #f6f7fb;
color:#0f172a;
}

.page{
  min-height:100vh;
}

.header{
  position: sticky;
  top:0;
  z-index:10;
  backdrop-filter: blur(10px);
  background: rgba(246,247,251,0.75);
  border-bottom: 1px solid rgba(15,23,42,0.08);
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  max-width: 1100px;
  margin: 0 auto;
  padding: 18px 20px;
}

.brand{
  flex: 1;
  display:flex;
  align-items:center;
  gap: 14px;
}
.nav{
  display: flex;
  gap: 8px;
}
.nav-btn{
  padding: 8px 14px;
  font-size: 13px;
  border-radius: 10px;
  border: 1px solid rgba(15,23,42,0.12);
  background: rgba(255,255,255,0.8);
  cursor: pointer;
  color: rgba(15,23,42,0.75);
}
.nav-btn.active{
  background: linear-gradient(135deg, rgba(99,102,241,0.2), rgba(34,211,238,0.2));
  border-color: rgba(99,102,241,0.35);
  color: rgba(67,56,202,1);
}

.logo{
  width: 44px;
  height: 44px;
  border-radius: 12px;
  display:flex;
  align-items:center;
  justify-content:center;
  background: linear-gradient(135deg, rgba(99,102,241,0.18), rgba(34,211,238,0.18));
  border: 1px solid rgba(15,23,42,0.08);
}

.title{
  font-size: 18px;
  font-weight: 700;
  letter-spacing: 0.2px;
}

.subtitle{
  font-size: 12px;
  color: rgba(15,23,42,0.65);
  margin-top: 2px;
}

.container{
  max-width:1100px;
  margin: 0 auto;
  padding: 22px 20px 40px;
}

</style>
