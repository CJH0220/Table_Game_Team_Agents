/// <reference types="../../node_modules/.vue-global-types/vue_3.5_0_0_0.d.ts" />
import { ref, onMounted } from "vue";
import { playtestStart, playtestStreamUrl, playtestListLogs, playtestSession, } from "../services/api";
const runId = ref("");
const running = ref(false);
const streaming = ref(false);
const streamEnded = ref(false);
const replayMode = ref(false);
const replayRunId = ref("");
const events = ref([]);
const historyItems = ref([]);
const historyLoading = ref(false);
function phaseLabel(phase) {
    const m = {
        show: "展示选牌",
        discard: "弃牌",
        play: "出牌",
    };
    return phase ? m[phase] || phase : "";
}
async function loadHistory() {
    historyLoading.value = true;
    try {
        const res = await playtestListLogs(30);
        historyItems.value = res.items || [];
    }
    catch (_) {
        historyItems.value = [];
    }
    historyLoading.value = false;
}
async function replay(rid) {
    replayMode.value = true;
    replayRunId.value = rid;
    runId.value = rid;
    streamEnded.value = false;
    events.value = [];
    try {
        const session = await playtestSession(rid);
        events.value = session.events || [];
    }
    catch (e) {
        console.error(e);
        events.value = [{ kind: "error", message: "加载回放失败" }];
    }
}
async function startGame() {
    if (running.value || streaming.value)
        return;
    replayMode.value = false;
    replayRunId.value = "";
    runId.value = "";
    events.value = [];
    streamEnded.value = false;
    running.value = true;
    try {
        const res = await playtestStart();
        runId.value = res.run_id;
        streaming.value = true;
        const url = playtestStreamUrl(res.run_id);
        const es = new EventSource(url);
        es.onmessage = (e) => {
            try {
                const data = JSON.parse(e.data);
                if (data.kind === "stream_end") {
                    streamEnded.value = true;
                    es.close();
                    streaming.value = false;
                    running.value = false;
                    loadHistory();
                    return;
                }
                events.value = [...events.value, data];
            }
            catch (_) { }
        };
        es.onerror = () => {
            es.close();
            streaming.value = false;
            running.value = false;
        };
    }
    catch (err) {
        running.value = false;
        console.error(err);
    }
}
onMounted(() => {
    loadHistory();
});
debugger; /* PartiallyEnd: #3632/scriptSetup.vue */
const __VLS_ctx = {};
let __VLS_components;
let __VLS_directives;
/** @type {__VLS_StyleScopedClasses['layout']} */ ;
/** @type {__VLS_StyleScopedClasses['btn']} */ ;
/** @type {__VLS_StyleScopedClasses['btn']} */ ;
/** @type {__VLS_StyleScopedClasses['btn']} */ ;
/** @type {__VLS_StyleScopedClasses['btn']} */ ;
/** @type {__VLS_StyleScopedClasses['empty']} */ ;
/** @type {__VLS_StyleScopedClasses['small']} */ ;
/** @type {__VLS_StyleScopedClasses['round-title']} */ ;
/** @type {__VLS_StyleScopedClasses['event-body']} */ ;
/** @type {__VLS_StyleScopedClasses['history-item']} */ ;
/** @type {__VLS_StyleScopedClasses['history-item']} */ ;
// CSS variable injection 
// CSS variable injection end 
__VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
    ...{ class: "playtest-page" },
});
__VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
    ...{ class: "layout" },
});
__VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
    ...{ class: "main" },
});
__VLS_asFunctionalElement(__VLS_intrinsicElements.section, __VLS_intrinsicElements.section)({
    ...{ class: "card control-card" },
});
__VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
    ...{ class: "card-head" },
});
__VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({});
__VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
    ...{ class: "card-title" },
});
__VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
    ...{ class: "card-subtitle" },
});
__VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
    ...{ class: "actions" },
});
__VLS_asFunctionalElement(__VLS_intrinsicElements.button, __VLS_intrinsicElements.button)({
    ...{ onClick: (__VLS_ctx.startGame) },
    ...{ class: "btn primary" },
    disabled: (__VLS_ctx.running || __VLS_ctx.streaming),
});
(__VLS_ctx.running ? "对局进行中…" : __VLS_ctx.streaming ? "接收中…" : "开始一局游戏测试");
if (__VLS_ctx.runId) {
    __VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
        ...{ class: "hint" },
    });
    __VLS_asFunctionalElement(__VLS_intrinsicElements.code, __VLS_intrinsicElements.code)({});
    (__VLS_ctx.runId);
    if (__VLS_ctx.replayMode) {
        __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
            ...{ class: "replay-tag" },
        });
    }
}
__VLS_asFunctionalElement(__VLS_intrinsicElements.section, __VLS_intrinsicElements.section)({
    ...{ class: "card stream-card" },
});
__VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
    ...{ class: "card-head" },
});
__VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
    ...{ class: "card-title" },
});
(__VLS_ctx.replayMode ? '对局回放' : '回合流式日志');
__VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
    ...{ class: "card-subtitle" },
});
if (__VLS_ctx.events.length === 0 && !__VLS_ctx.streaming && !__VLS_ctx.running) {
    __VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
        ...{ class: "empty" },
    });
}
else {
    __VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
        ...{ class: "events-list" },
    });
    for (const [ev, eIdx] of __VLS_getVForSourceType((__VLS_ctx.events))) {
        (eIdx);
        if (ev.kind === 'round_start') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
                ...{ class: "round-title" },
            });
            (ev.round ?? 0);
        }
        __VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
            ...{ class: (['event', `event-${ev.kind}`]) },
        });
        if (ev.kind === 'game_start') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-msg" },
            });
            (ev.message);
        }
        else if (ev.kind === 'round_start') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-msg" },
            });
            (ev.message);
        }
        else if (ev.kind === 'draw') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-msg" },
            });
            (ev.message);
        }
        else if (ev.kind === 'player_thought') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-player" },
            });
            (ev.player_id);
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-phase" },
            });
            (__VLS_ctx.phaseLabel(ev.phase));
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-thought" },
            });
            (ev.thought || ev.message);
        }
        else if (ev.kind === 'show') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-msg" },
            });
            (ev.message);
        }
        else if (ev.kind === 'discard') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-msg" },
            });
            (ev.message);
        }
        else if (ev.kind === 'play') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-msg" },
            });
            (ev.message);
        }
        else if (ev.kind === 'battle') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-msg" },
            });
            (ev.message);
        }
        else if (ev.kind === 'round_end') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-msg" },
            });
            (ev.message);
        }
        else if (ev.kind === 'game_over') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-msg" },
            });
            (ev.message);
        }
        else if (ev.kind === 'win_speech') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-player" },
            });
            (ev.player_id);
            __VLS_asFunctionalElement(__VLS_intrinsicElements.p, __VLS_intrinsicElements.p)({
                ...{ class: "event-body" },
            });
            (ev.message);
        }
        else if (ev.kind === 'interact') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-msg" },
            });
            (ev.from_id);
            (ev.to_id);
            (ev.message);
        }
        else if (ev.kind === 'player_report') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
                ...{ class: "event-report" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-player" },
            });
            (ev.player_id);
            __VLS_asFunctionalElement(__VLS_intrinsicElements.pre, __VLS_intrinsicElements.pre)({
                ...{ class: "event-body pre" },
            });
            (ev.report);
        }
        else if (ev.kind === 'analyst_summary') {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
                ...{ class: "event-analyst" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-icon" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-player" },
            });
            __VLS_asFunctionalElement(__VLS_intrinsicElements.pre, __VLS_intrinsicElements.pre)({
                ...{ class: "event-body pre" },
            });
            (ev.message);
        }
        else {
            __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
                ...{ class: "event-msg" },
            });
            (ev.message || JSON.stringify(ev));
        }
    }
}
if (__VLS_ctx.streamEnded && !__VLS_ctx.replayMode) {
    __VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
        ...{ class: "stream-ended" },
    });
}
__VLS_asFunctionalElement(__VLS_intrinsicElements.aside, __VLS_intrinsicElements.aside)({
    ...{ class: "history-card card" },
});
__VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
    ...{ class: "card-head" },
});
__VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
    ...{ class: "card-title" },
});
__VLS_asFunctionalElement(__VLS_intrinsicElements.button, __VLS_intrinsicElements.button)({
    ...{ onClick: (__VLS_ctx.loadHistory) },
    ...{ class: "btn ghost small" },
    disabled: (__VLS_ctx.historyLoading),
});
if (__VLS_ctx.historyLoading) {
    __VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
        ...{ class: "empty small" },
    });
}
else if (__VLS_ctx.historyItems.length === 0) {
    __VLS_asFunctionalElement(__VLS_intrinsicElements.div, __VLS_intrinsicElements.div)({
        ...{ class: "empty small" },
    });
}
else {
    __VLS_asFunctionalElement(__VLS_intrinsicElements.ul, __VLS_intrinsicElements.ul)({
        ...{ class: "history-list" },
    });
    for (const [it] of __VLS_getVForSourceType((__VLS_ctx.historyItems))) {
        __VLS_asFunctionalElement(__VLS_intrinsicElements.li, __VLS_intrinsicElements.li)({
            ...{ onClick: (...[$event]) => {
                    if (!!(__VLS_ctx.historyLoading))
                        return;
                    if (!!(__VLS_ctx.historyItems.length === 0))
                        return;
                    __VLS_ctx.replay(it.run_id);
                } },
            key: (it.run_id),
            ...{ class: (['history-item', { active: __VLS_ctx.replayRunId === it.run_id }]) },
        });
        __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
            ...{ class: "history-id" },
        });
        (it.run_id.slice(0, 8));
        __VLS_asFunctionalElement(__VLS_intrinsicElements.span, __VLS_intrinsicElements.span)({
            ...{ class: "history-meta" },
        });
        (it.mtime);
    }
}
/** @type {__VLS_StyleScopedClasses['playtest-page']} */ ;
/** @type {__VLS_StyleScopedClasses['layout']} */ ;
/** @type {__VLS_StyleScopedClasses['main']} */ ;
/** @type {__VLS_StyleScopedClasses['card']} */ ;
/** @type {__VLS_StyleScopedClasses['control-card']} */ ;
/** @type {__VLS_StyleScopedClasses['card-head']} */ ;
/** @type {__VLS_StyleScopedClasses['card-title']} */ ;
/** @type {__VLS_StyleScopedClasses['card-subtitle']} */ ;
/** @type {__VLS_StyleScopedClasses['actions']} */ ;
/** @type {__VLS_StyleScopedClasses['btn']} */ ;
/** @type {__VLS_StyleScopedClasses['primary']} */ ;
/** @type {__VLS_StyleScopedClasses['hint']} */ ;
/** @type {__VLS_StyleScopedClasses['replay-tag']} */ ;
/** @type {__VLS_StyleScopedClasses['card']} */ ;
/** @type {__VLS_StyleScopedClasses['stream-card']} */ ;
/** @type {__VLS_StyleScopedClasses['card-head']} */ ;
/** @type {__VLS_StyleScopedClasses['card-title']} */ ;
/** @type {__VLS_StyleScopedClasses['card-subtitle']} */ ;
/** @type {__VLS_StyleScopedClasses['empty']} */ ;
/** @type {__VLS_StyleScopedClasses['events-list']} */ ;
/** @type {__VLS_StyleScopedClasses['round-title']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-msg']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-msg']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-msg']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-player']} */ ;
/** @type {__VLS_StyleScopedClasses['event-phase']} */ ;
/** @type {__VLS_StyleScopedClasses['event-thought']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-msg']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-msg']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-msg']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-msg']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-msg']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-msg']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-player']} */ ;
/** @type {__VLS_StyleScopedClasses['event-body']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-msg']} */ ;
/** @type {__VLS_StyleScopedClasses['event-report']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-player']} */ ;
/** @type {__VLS_StyleScopedClasses['event-body']} */ ;
/** @type {__VLS_StyleScopedClasses['pre']} */ ;
/** @type {__VLS_StyleScopedClasses['event-analyst']} */ ;
/** @type {__VLS_StyleScopedClasses['event-icon']} */ ;
/** @type {__VLS_StyleScopedClasses['event-player']} */ ;
/** @type {__VLS_StyleScopedClasses['event-body']} */ ;
/** @type {__VLS_StyleScopedClasses['pre']} */ ;
/** @type {__VLS_StyleScopedClasses['event-msg']} */ ;
/** @type {__VLS_StyleScopedClasses['stream-ended']} */ ;
/** @type {__VLS_StyleScopedClasses['history-card']} */ ;
/** @type {__VLS_StyleScopedClasses['card']} */ ;
/** @type {__VLS_StyleScopedClasses['card-head']} */ ;
/** @type {__VLS_StyleScopedClasses['card-title']} */ ;
/** @type {__VLS_StyleScopedClasses['btn']} */ ;
/** @type {__VLS_StyleScopedClasses['ghost']} */ ;
/** @type {__VLS_StyleScopedClasses['small']} */ ;
/** @type {__VLS_StyleScopedClasses['empty']} */ ;
/** @type {__VLS_StyleScopedClasses['small']} */ ;
/** @type {__VLS_StyleScopedClasses['empty']} */ ;
/** @type {__VLS_StyleScopedClasses['small']} */ ;
/** @type {__VLS_StyleScopedClasses['history-list']} */ ;
/** @type {__VLS_StyleScopedClasses['history-id']} */ ;
/** @type {__VLS_StyleScopedClasses['history-meta']} */ ;
var __VLS_dollars;
const __VLS_self = (await import('vue')).defineComponent({
    setup() {
        return {
            runId: runId,
            running: running,
            streaming: streaming,
            streamEnded: streamEnded,
            replayMode: replayMode,
            replayRunId: replayRunId,
            events: events,
            historyItems: historyItems,
            historyLoading: historyLoading,
            phaseLabel: phaseLabel,
            loadHistory: loadHistory,
            replay: replay,
            startGame: startGame,
        };
    },
});
export default (await import('vue')).defineComponent({
    setup() {
        return {};
    },
});
; /* PartiallyEnd: #4569/main.vue */
