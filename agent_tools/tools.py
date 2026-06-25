from langchain.tools import tool
from django.contrib.auth import get_user_model
from link.models import ShortLink
import uuid
import re
from django_redis import get_redis_connection
from agent_tools.context import current_user_id

User = get_user_model()



@tool
def create_shortlink(original_url: str,custom_code:str="") -> str:
    """
    仅当用户明确要求「创建短链接」「缩短网址」「生成短链接」等操作，且提供了完整长网址时，才调用此工具。
    如果用户只发送了一个链接但没有说明意图，或者意图不明确，绝对不要调用此工具，应先询问用户需要做什么。
    参数:
    - original_url: 用户提供的完整长网址，必须以 http:// 或 https:// 开头
    - custom_code: 可选的自定义后缀，不提供则自动生成
    """
    user_id=current_user_id.get()   # 获取当前用户的ID
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return "用户不存在"

    # 校验原始链接
    if not original_url:
        return "输入的原始链接不能为空"

    original_url = original_url.strip()

    if not original_url.startswith(("http://", "https://")):
        domain_reg = r'^[a-zA-Z0-9][a-zA-Z0-9.-]*\.[a-zA-Z]{2,}$'
        if re.match(domain_reg, original_url):
            original_url = "https://" + original_url
        else:
            return "请输入有效的网址"

    url_reg = r'^https?://[a-zA-Z0-9][a-zA-Z0-9.-]*(\.[a-zA-Z]{2,})+(/[a-zA-Z0-9._~:/?#[\]@!$&\'()*+,;=%-]*)?$'
    if not re.match(url_reg, original_url):
        return "只支持 http 和 https 协议的有效网址"

    # 校验自定义后缀
    if custom_code:
        code_reg = r'^[a-zA-Z0-9_-]+$'
        if not re.match(code_reg, custom_code):
            return "自定义后缀只能包含字母、数字、下划线和短横线"
    else:
        custom_code = uuid.uuid4().hex[:6]

    # 确保短码唯一
    while ShortLink.objects.filter(short_url=custom_code).exists():
        custom_code = uuid.uuid4().hex[:6]

    # 创建记录
    shortlink=ShortLink(
        user=user,
        original_url=original_url,
        short_url=custom_code,
    )
    shortlink.save()

    # 写入 Redis 缓存
    conn = get_redis_connection("default")
    key = f"short_link:{shortlink.short_url}"
    conn.hset(key, mapping={
        'id': shortlink.id,
        'original_url': shortlink.original_url,
        'is_active': int(shortlink.is_active),
        'is_delete': int(shortlink.is_delete),
    })
    conn.expire(key, 60 * 60 * 24 * 30)

    return f"创建成功: {shortlink.short_url}"

@tool
def set_shortlink_status(short_url:str,action:str) -> str:
    """
    仅当用户明确要求「暂停」「停用」「启用」「开启」某个短链接时，才调用此工具。
    用户必须指定短链接的短码（如 'abc123'），否则必须追问用户要操作哪个链接。
    参数:
    - short_url: 要切换状态的短链接短码
    - action: 目标状态，"enable" 表示启用，"disable" 表示暂停
    """
    user_id=current_user_id.get()

    try:
        shortlink=ShortLink.objects.get(short_url=short_url,user_id=user_id,is_delete=False)
    except ShortLink.DoesNotExist:
        return "短链接不存在或已被删除，请检查短码是否正确"

    # 根据 action 确定目标状态
    if action == "enable":
        target = True
        action_text = "启用"
    elif action == "disable":
        target = False
        action_text = "暂停"
    else:
        return "无效的操作类型，action 只能是 enable 或 disable"

    # 幂等检查：已经是目标状态则无需操作
    if shortlink.is_active == target:
        return f"短链接 {shortlink.short_url} 已经是{action_text}状态，无需操作"

    # 更新数据库
    shortlink.is_active = target
    shortlink.save()

    # 更新缓存
    conn=get_redis_connection("default")
    key=f"short_link:{shortlink.short_url}"
    if not conn.exists(key):
        conn.hset(key,mapping={
            'id': shortlink.id,
            'original_url': shortlink.original_url,
            'is_active': int(shortlink.is_active),
            'is_delete': int(shortlink.is_delete),
        })
        conn.expire(key,60*60*24*30)
    conn.hset(key,'is_active',int(shortlink.is_active))

    return f"状态设置成功: {shortlink.short_url} 已 {action_text}"

@tool
def delete_shortlink(short_url:str) -> str:
    """
    仅当用户明确要求「删除」「移除」某个短链接时，才调用此工具。
    用户必须指定短链接的短码（如 'abc123'），否则必须追问用户要操作哪个链接。
    删除操作不可逆，建议在用户确认后再调用。
    参数:
    - short_url: 要删除的短链接短码
    """
    user_id=current_user_id.get()
    try:
        shortlink=ShortLink.objects.get(short_url=short_url,user_id=user_id,is_delete=False)
    except ShortLink.DoesNotExist:
        return "短链接不存在或已被删除，请检查短码是否正确"

    # 数据库软删除
    shortlink.is_delete=True
    shortlink.save()

    # 删除缓存
    conn=get_redis_connection("default")
    key=f"short_link:{shortlink.short_url}"
    conn.delete(key)

    return f"{shortlink.short_url} 已删除"

@tool
def get_shortlink_info(short_url:str) -> str:
    """
    仅当用户明确要求查看某个短链接的「详情」「信息」「状态」「点击量」时，才调用此工具。
    用户必须指定短链接的短码（如 'abc123'），否则必须追问用户要查看哪个链接。
    参数:
    - short_url: 要查询的短链接短码
    """
    user_id=current_user_id.get()
    try:
        shortlink=ShortLink.objects.get(short_url=short_url,user_id=user_id,is_delete=False)
    except ShortLink.DoesNotExist:
        return "短链接不存在或已被删除，请检查短码是否正确"

    return (
        f"短链接: {shortlink.short_url}\n"
        f"原始长网址: {shortlink.original_url}\n"
        f"当前状态: {'启用' if shortlink.is_active else '暂停'}\n"
        f"点击量: {shortlink.click_count}\n"
        f"创建时间: {shortlink.create_time.strftime('%Y-%m-%d %H:%M')}"
    )

@tool
def list_shortlinks() -> str:
    """
    仅当用户明确要求「列出所有链接」「查看我的链接」「我有多少链接」等时，才调用此工具。
    该工具无需参数，会返回当前用户所有未删除的短链接列表。
    """
    user_id=current_user_id.get()
    shortlinks=ShortLink.objects.filter(user_id=user_id,is_delete=False).order_by('-create_time')
    if not shortlinks.exists():
        return "该用户暂无短链接"

    lines=["短链接列表:"]
    for i,s in enumerate(shortlinks,1):
        status="启用" if s.is_active else "暂停"
        lines.append(
            f"{i}. [{s.short_url}] {s.original_url} | {status} | 点击:{s.click_count} | {s.create_time.strftime('%Y-%m-%d %H:%M')}"
        )
    return "\n".join(lines)



