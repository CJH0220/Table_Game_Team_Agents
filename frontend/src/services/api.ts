import axios from "axios"

export async function improveText(text:string){

const response = await axios.post(
"http://localhost:8000/design",
{game_text:text}
)

return response.data
}

export type TaskResponse = {
  task_type: "copy_edit" | "image" | "mechanics" | "unsupported"
  message: string
  improved_text?: string | null
  image_prompt?: string | null
  image_url?: string | null
  mechanics_text?: string | null
  run_id?: string | null
}

export async function submitTask(userInput: string): Promise<TaskResponse> {
  const response = await axios.post("http://localhost:8000/task", {
    user_input: userInput
  })
  return response.data
}

export type LogListItem = {
  run_id: string
  file: string
  size: number
  mtime: string
}

export async function listLogs(limit = 50): Promise<{items: LogListItem[]}> {
  const response = await axios.get("http://localhost:8000/logs", { params: { limit } })
  return response.data
}

export async function getLog(runId: string): Promise<any> {
  const response = await axios.get(`http://localhost:8000/logs/${runId}`)
  return response.data
}

// ---------- 游戏测试 ----------
const PLAYTEST_BASE = "http://localhost:8000/playtest"

export async function playtestStart(): Promise<{ run_id: string; message: string }> {
  const response = await axios.post(`${PLAYTEST_BASE}/start`)
  return response.data
}

export function playtestStreamUrl(runId: string): string {
  return `${PLAYTEST_BASE}/stream/${runId}`
}

export async function playtestSession(runId: string): Promise<PlaytestSession> {
  const response = await axios.get(`${PLAYTEST_BASE}/session/${runId}`)
  return response.data
}

export async function playtestListLogs(limit = 30): Promise<{ items: PlaytestLogItem[] }> {
  const response = await axios.get(`${PLAYTEST_BASE}/logs`, { params: { limit } })
  return response.data
}

export type PlaytestLogItem = {
  run_id: string
  file: string
  size: number
  mtime: string
}

export type PlaytestSession = {
  run_id: string
  player_ids: string[]
  player_names: string[]
  winner_index?: number
  events: PlaytestEvent[]
  player_reports?: string[]
  analyst_summary?: string
  ended_at?: string
}

export type PlaytestEvent = {
  kind: string
  message?: string
  player_id?: string
  player_index?: number
  thought?: string
  phase?: string
  report?: string
  [key: string]: unknown
}
