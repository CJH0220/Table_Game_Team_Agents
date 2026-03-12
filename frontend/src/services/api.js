import axios from "axios";
export async function improveText(text) {
    const response = await axios.post("http://localhost:8000/design", { game_text: text });
    return response.data;
}
export async function submitTask(userInput) {
    const response = await axios.post("http://localhost:8000/task", {
        user_input: userInput
    });
    return response.data;
}
export async function listLogs(limit = 50) {
    const response = await axios.get("http://localhost:8000/logs", { params: { limit } });
    return response.data;
}
export async function getLog(runId) {
    const response = await axios.get(`http://localhost:8000/logs/${runId}`);
    return response.data;
}
// ---------- 游戏测试 ----------
const PLAYTEST_BASE = "http://localhost:8000/playtest";
export async function playtestStart() {
    const response = await axios.post(`${PLAYTEST_BASE}/start`);
    return response.data;
}
export function playtestStreamUrl(runId) {
    return `${PLAYTEST_BASE}/stream/${runId}`;
}
export async function playtestSession(runId) {
    const response = await axios.get(`${PLAYTEST_BASE}/session/${runId}`);
    return response.data;
}
export async function playtestListLogs(limit = 30) {
    const response = await axios.get(`${PLAYTEST_BASE}/logs`, { params: { limit } });
    return response.data;
}
