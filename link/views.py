from django.db.models import F
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views import View
import uuid

from django_redis import get_redis_connection

from link.models import ShortLink
import re

from link.task import record_click_log


# 生成短链接接口
class CreateShortLinkView(View):
    def post(self, request):
        """生成短链接"""
        # 验证用户登录
        user = request.user
        if not user.is_authenticated:
            return JsonResponse({'code': 400, 'msg': '请先登录'})

        # 接收参数
        original_url = request.POST.get('original_url')   # 原始链接
        custom_code=request.POST.get('custom_code')       # 自定义后缀

        # 【校验参数】
        # ======================================================================
        # 1. 原始链接不能为空
        if not original_url:
            return JsonResponse({'code': 400, 'msg': '输入的原始链接不能为空'})

        # 清理URL（去除首尾空格）
        original_url = original_url.strip()


        # 2. 自动补全https协议
        if not original_url.startswith(("http://", "https://")):
            # 匹配域名格式
            domain_reg = r'^[a-zA-Z0-9][a-zA-Z0-9.-]*\.[a-zA-Z]{2,}$'
            if re.match(domain_reg, original_url):
                original_url = "https://" + original_url
            else:
                return JsonResponse({"code": 400, "msg": "请输入有效的网址"})

        # 3. 完整校验url整体格式
        url_reg = r'^https?://[a-zA-Z0-9][a-zA-Z0-9.-]*(\.[a-zA-Z]{2,})+(/[a-zA-Z0-9._~:/?#[\]@!$&\'()*+,;=%-]*)?$'
        if not re.match(url_reg, original_url):
            return JsonResponse({"code": 400, "msg": "只支持 http 和 https 协议的有效网址"})

        # 4. 校验自定义短链接后缀
        if custom_code:
            code_reg = r'^[a-zA-Z0-9_-]+$'
            if not re.match(code_reg, custom_code):
                return JsonResponse({"code": 400, "msg": "自定义后缀只能包含字母、数字、下划线和短横线"})
        # ========================================================================

        # 生成自定义短链接后缀
        # 如果用户没有输入自定义后缀，自动生成一个
        if not custom_code:
            custom_code = uuid.uuid4().hex[:6]   # 生成6位随机字符串

        # 在保存记录之前先校验短链接是否存在（用while循环）
        while ShortLink.objects.filter(short_url=custom_code).exists():
            custom_code = uuid.uuid4().hex[:6]

        # 生成记录
        shortlink=ShortLink.objects.create(
            original_url=original_url,
            short_url=custom_code,   # 数据库只存短码
            user=user,
        )

        # 缓存写入
        conn=get_redis_connection("default")
        key=f"short_link:{shortlink.short_url}"
        conn.hset(key,mapping={
            'id': shortlink.id,
            'original_url': shortlink.original_url,
            'is_active': int(shortlink.is_active),
            'is_delete': int(shortlink.is_delete),
        })
        conn.expire(key,60*60*24*30)   # 30天

        # 返回结果
        full_short_url = f"{request.scheme}://{request.get_host()}/{shortlink.short_url}"
        return JsonResponse({
            'code': 200,
            'msg': '生成成功',
            'short_url': shortlink.short_url,  # 短码
            'full_url': full_short_url  # 完整URL
        })




# 短链接跳转--核心功能：用户点击短链接后，重定向到原始链接页面
class ShortLinkRedirectView(View):
    def get(self, request, short_url):
        # 先从缓存里面查
        conn=get_redis_connection("default")
        key=f"short_link:{short_url}"
        data=conn.hgetall(key)
        if data:
            id=data.get('id')
            original_url=data.get('original_url')
            # is_active=data.get('is_active')  # 字符串1
            # is_delete=data.get('is_delete')  # 字符串0
            is_active=int(data.get('is_active'))
            is_delete=int(data.get('is_delete'))
        else:
            # 查数据库
            shortlink=ShortLink.objects.filter(short_url=short_url).first()
            if not shortlink:
                return render(request, 'redirect_error.html', {
                    'title': '短链接不存在',
                    'message': '您访问的短链接不存在'
                }, status=404)
            # 写入缓存
            conn.hset(key,mapping={
                'id': shortlink.id,
                'original_url': shortlink.original_url,
                'is_active': int(shortlink.is_active),
                'is_delete': int(shortlink.is_delete),
            })
            # 设置ttl
            conn.expire(key,60*60*24*30)   # 30天

            id=shortlink.id
            original_url=shortlink.original_url
            is_active=shortlink.is_active
            is_delete=shortlink.is_delete

        if not is_active or is_delete:
            return render(request, 'redirect_error.html', {
                'title': '链接已失效',
                'message': '该短链接已被禁用或删除'
            }, status=404)

        # 增加点击次数（原子操作）
        ShortLink.objects.filter(id=id).update(click_count=F('click_count') + 1)

        # 异步记录点击日志
        record_click_log.delay(
            shortlink_id=id,
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent_string=request.META.get('HTTP_USER_AGENT'),
            referer=request.META.get('HTTP_REFERER', ''),
        )

        # 重定向到原始链接
        return redirect(original_url)


# 短链接状态切换
# 路由：POST /link/<int:link_id>/toggle/ — 切换 is_active 状态
class LinkStatusToggleView(View):
    def post(self,request,shortlink_id):
        """切换is_active状态:先更新数据库，再更新缓存"""
        try:
            shortlink=ShortLink.objects.get(id=shortlink_id)
        except ShortLink.DoesNotExist:
            return JsonResponse({'code': 400, 'msg': '短链接不存在'})

        # 只有创建者才能切换状态
        if shortlink.user != request.user:
            return JsonResponse({'code': 403, 'msg': '无权操作'})

        # 切换状态（数据库）
        shortlink.is_active=not shortlink.is_active
        shortlink.save()

        # 切换状态（缓存）
        conn=get_redis_connection("default")
        key=f"short_link:{shortlink.short_url}"
        # 防止这个缓存不存在，直接hset会创建一个新的缓存只有is_active字段
        if not conn.exists(key):
            # 不存在先回填完整缓存
            conn.hset(key,mapping={
                'id': shortlink.id,
                'original_url': shortlink.original_url,
                'is_active': int(shortlink.is_active),
                'is_delete': int(shortlink.is_delete),
            })
            conn.expire(key,60*60*24*30)   # 30天
        conn.hset(key,'is_active',int(shortlink.is_active))

        # 返回结果
        return JsonResponse({'code': 200, 'msg': '状态切换成功', 'is_active': shortlink.is_active})

# 删除短链接
# 路由：POST /link/<int:link_id>/delete/ — 软删除（is_delete = True）
class LinkDeleteView(View):
    def post(self,request,shortlink_id):
        try:
            shortlink=ShortLink.objects.get(id=shortlink_id)
        except ShortLink.DoesNotExist:
            return JsonResponse({'code': 400, 'msg': '短链接不存在'})

        # 只有创建者才能删除
        if shortlink.user != request.user:
            return JsonResponse({'code': 403, 'msg': '无权操作'})

        # 数据库删除
        shortlink.is_delete=True
        shortlink.save()

        # 缓存删除
        conn=get_redis_connection("default")
        key=f"short_link:{shortlink.short_url}"
        conn.delete(key)

        # 返回结果
        return JsonResponse({'code': 200, 'msg': '删除成功'})
