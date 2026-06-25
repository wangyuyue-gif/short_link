import json
import uuid

from django.http import JsonResponse
from django_redis import get_redis_connection
from langchain_community.chat_models import ChatTongyi
from langchain.agents import create_agent
from django.conf import settings

from agent_tools.callbacks import AgentLoggingCallback
from agent_tools.tools import create_shortlink, set_shortlink_status, delete_shortlink, get_shortlink_info, list_shortlinks
from django.views.generic import View
from agent_tools.context import current_user_id
from agent_tools.system_prompt import SYSTEM_PROMPT
import traceback



import logging
logger=logging.getLogger('agent')

def get_agent():
    llm = ChatTongyi(
        dashscope_api_key=settings.DASHSCOPE_API_KEY,
        model="deepseek-v4-flash",
        temperature=0
    )

    tools = [create_shortlink, set_shortlink_status, delete_shortlink, get_shortlink_info, list_shortlinks]

    # 创建 Agent
    agent = create_agent(
        llm,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
    )

    return agent

def get_history(user_id:int)->list:
    """获取用户和agent的会话历史"""
    # 会话消息存储在 redis 中，每个用户一个list，每个元素是一个json字符串
    # [{"role":"user","content":"你好"},{"role":"agent","content":"你好，有什么我可以帮助你的吗？"}]
    try:
        conn=get_redis_connection("default")
        key=f"short_link_agent_history:{user_id}"
        raw_list=conn.lrange(key,0,-1)
        history_list=[]
        for i in raw_list:
            history_list.append(json.loads(i))
        return history_list
    except Exception:
        return []

def save_message(user_id:int, message:dict):
    """保存用户和agent的会话消息"""
    try:
        conn=get_redis_connection("default")
        key=f"short_link_agent_history:{user_id}"
        conn.rpush(key,json.dumps(message,ensure_ascii=False))
        conn.ltrim(key,-20,-1)    # 只保留最新的20条
    except Exception:
        pass

# agent交互接口
class AgentChatView(View):
    def post(self, request):
        # 为每个请求生成一个唯一的 trace_id
        trace_id=uuid.uuid4().hex[:8]

        # 验证用户登录
        if not request.user.is_authenticated:
            return JsonResponse({"code":401,"msg":"请先登录"})

        # 将当前用户 ID 绑定到本线程的上下文变量
        user_id=request.user.id
        current_user_id.set(user_id)

        # 解析请求体，拿到message
        try:
            data=json.loads(request.body)
            message=data.get("message","").strip()
        except json.JSONDecodeError:
            return JsonResponse({"code":400,"msg":"请求体格式错误"})
        # 验证 message 是否为空
        if not message:
            return JsonResponse({"code":400,"msg":"请输入消息"})


        logger.info(f"[trace_id={trace_id}]|[user_id={user_id}]|[请求]: 用户请求为{message}")

        # 获取历史,拼接完整消息
        history_list=get_history(user_id)
        messages=history_list+[{"role":"user","content":message}]

        # 调用agent
        callback=AgentLoggingCallback(trace_id, user_id, logger)
        try:
            agent=get_agent()
            response=agent.invoke({"messages":messages},config={"callbacks":[callback]})
        except Exception:
            logger.error(f"[trace_id={trace_id}]|[user_id={user_id}]|[错误]\n{traceback.format_exc()}")
            return JsonResponse({"code": 500, "msg": "服务内部错误，请稍后再试"})



        # 抽取结果
        agent_messages=response.get("messages",[])
        ai_reply=""
        for msg in agent_messages:
            if hasattr(msg, "content") and getattr(msg, "type", "") == "ai":
                ai_reply=msg.content
        if not ai_reply:
            ai_reply="抱歉，我暂时无法处理你的请求，请稍后再试"

        logger.info(f"[trace_id={trace_id}]|[user_id={user_id}]|[最终回复]:{ai_reply}")

        # 保存消息
        save_message(user_id, {"role":"user","content":message})
        save_message(user_id, {"role":"assistant","content":ai_reply})

        # 返回结果
        return JsonResponse({"code":200,"msg":"success","data":{"reply":ai_reply}})






