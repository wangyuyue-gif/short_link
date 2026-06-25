import logging
from langchain_core.callbacks import BaseCallbackHandler


class AgentLoggingCallback(BaseCallbackHandler):
    """Agent 执行流程的日志回调"""

    def __init__(self, trace_id: str, user_id: int, logger: logging.Logger):
        self.trace_id = trace_id
        self.user_id = user_id
        self.logger = logger
        self._tool_count = 0

    def _prefix(self) -> str:
        """返回日志前缀"""
        return f"[trace_id={self.trace_id}]|[user_id={self.user_id}]"

    # ---------- 工具调用 ----------
    def on_tool_start(self, serialized, input_str, **kwargs):
        self._tool_count += 1
        tool_name = serialized.get("name", "?")
        self.logger.info(
            f"{self._prefix()}|[工具调用#{self._tool_count}] tool={tool_name} | input={input_str[:200]}"
        )

    def on_tool_end(self, output, **kwargs):
        self.logger.info(
            f"{self._prefix()}|[工具返回值#{self._tool_count}] output={str(output)[:200]}"
        )

    def on_tool_error(self, error, **kwargs):
        self.logger.error(
            f"{self._prefix()}|[工具错误#{self._tool_count}] error={error}"
        )

    # ---------- LLM 推理 ----------
    def on_llm_start(self, serialized, prompts, **kwargs):
        self.logger.debug(
            f"{self._prefix()}|[LLM开始] model={serialized.get('name', '?')}"
        )

    def on_llm_error(self, error, **kwargs):
        self.logger.error(
            f"{self._prefix()}|[LLM错误] error={error}"
        )