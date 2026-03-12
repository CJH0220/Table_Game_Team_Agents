from app.agents.chief_designer_agent import ChiefDesignerAgent
from app.agents.narrative_designer_agent import NarrativeAgent
from app.agents.act_designer_agent import ActDesignerAgent
from app.agents.mechanics_designer_agent import MechanicsDesignerAgent
from app.models.task_model import TaskResponse, TaskType
from app.services.doubao_image_service import DoubaoImageService
from app.services.run_log_service import RunLogService, RunTimer


class DesignService:

    def __init__(self):

        self.chief = ChiefDesignerAgent()

        self.narrative = NarrativeAgent()
        self.act = ActDesignerAgent()
        self.mechanics = MechanicsDesignerAgent()
        self._doubao: DoubaoImageService = None
        self._runlog = RunLogService()

    def process(self, text: str):

        guidance = self.chief.analyze(text)

        improved = self.narrative.improve(text, guidance)

        return improved

    def process_user_input(self, user_input: str) -> TaskResponse:
        timer = RunTimer()
        run_id = self._runlog.new_run_id()

        task_type, route_trace = self.chief.classify_with_trace(user_input)
        log_payload = {
            "input": {"user_input": user_input},
            "routing": {"task_type": task_type.value, "trace": route_trace},
            "agents": {},
            "doubao": {},
            "result": {},
            "timing_ms": {},
        }

        if task_type == TaskType.COPY_EDIT:
            guidance = self.chief.analyze(user_input)
            improved = self.narrative.improve(user_input, guidance)
            log_payload["agents"] = {
                "chief_designer_agent": {"last_answer": guidance},
                "narrative_designer_agent": {"last_answer": improved},
            }
            log_payload["result"] = {
                "task_type": TaskType.COPY_EDIT.value,
                "message": "已完成文案优化。",
            }
            log_payload["timing_ms"] = {"total": timer.ms()}
            self._runlog.write(run_id, log_payload)
            return TaskResponse(
                task_type=TaskType.COPY_EDIT.value,
                message="已完成文案优化。",
                improved_text=improved,
                run_id=run_id,
            )

        if task_type == TaskType.MECHANICS:
            mech_suggestion = self.mechanics.design(user_input)
            log_payload["agents"] = {
                "mechanics_designer_agent": {"last_answer": mech_suggestion},
            }
            log_payload["result"] = {
                "task_type": TaskType.MECHANICS.value,
                "message": "已生成机制设计建议。",
            }
            log_payload["timing_ms"] = {"total": timer.ms()}
            self._runlog.write(run_id, log_payload)
            return TaskResponse(
                task_type=TaskType.MECHANICS.value,
                message="已生成机制设计建议。",
                mechanics_text=mech_suggestion,
                run_id=run_id,
            )

        if task_type == TaskType.IMAGE:
            image_prompt = self.act.to_image_prompt(user_input)
            try:
                if self._doubao is None:
                    self._doubao = DoubaoImageService()
                url = self._doubao.generate_image_url(image_prompt)
                log_payload["agents"] = {
                    "act_designer_agent": {"last_answer": image_prompt},
                }
                log_payload["doubao"] = {"image_url": url}
                log_payload["result"] = {
                    "task_type": TaskType.IMAGE.value,
                    "message": "已生成图片。",
                }
                log_payload["timing_ms"] = {"total": timer.ms()}
                self._runlog.write(run_id, log_payload)
                return TaskResponse(
                    task_type=TaskType.IMAGE.value,
                    message="已生成图片。",
                    image_prompt=image_prompt,
                    image_url=url,
                    run_id=run_id,
                )
            except Exception as e:
                log_payload["agents"] = {
                    "act_designer_agent": {"last_answer": image_prompt},
                }
                log_payload["doubao"] = {"error": str(e)}
                log_payload["result"] = {
                    "task_type": TaskType.UNSUPPORTED.value,
                    "message": f"图片生成暂不可用：{e}",
                }
                log_payload["timing_ms"] = {"total": timer.ms()}
                self._runlog.write(run_id, log_payload)
                return TaskResponse(
                    task_type=TaskType.UNSUPPORTED.value,
                    message=f"图片生成暂不可用：{e}",
                    run_id=run_id,
                )

        log_payload["result"] = {
            "task_type": TaskType.UNSUPPORTED.value,
            "message": "暂时无法处理",
        }
        log_payload["timing_ms"] = {"total": timer.ms()}
        self._runlog.write(run_id, log_payload)
        return TaskResponse(
            task_type=TaskType.UNSUPPORTED.value,
            message="暂时无法处理",
            run_id=run_id,
        )
