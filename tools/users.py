# 用户模块的工具函数


# 生成并发送验证码
import random

from django.core.mail import send_mail
from django_redis import get_redis_connection

from short_link import settings

def send_code(email):
    """生成并发送验证码"""
    conn = get_redis_connection('default')
    # 1. 限流判断：同一邮箱60秒内只能发一次
    limit_key = f"email_send_limit:{email}"
    if conn.exists(limit_key):
        return False, "发送过于频繁，请等待1分钟后重试"
    # 设置冷却标记，有效期60秒
    conn.set(limit_key, 1, ex=60)

    # 2. 生成6位验证码
    code = random.randint(100000, 999999)

    # 3. 缓存验证码到redis，5分钟有效期
    code_key = f"short_link_code:{email}"
    conn.set(code_key, code, ex=60*5)

    # 4. 邮件标题、正文
    subject = "【短链接平台】注册验证码"
    message = f"您好！\n您的验证码是：{code}\n有效期5分钟，请勿泄露给他人。"

    # 5. 发送邮件
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False
        )
        return True, "验证码邮件已发送，请查收（垃圾箱也请留意）"
    except Exception as e:
        return False, f"发送失败：{str(e)}"


