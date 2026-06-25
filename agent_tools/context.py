from contextvars import ContextVar

# 上下文变量：当前登录用户 ID，默认值为 0（表示未登录）
current_user_id: ContextVar[int] = ContextVar("current_user_id", default=0)