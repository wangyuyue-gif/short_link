from django.contrib.auth import login, logout
from django.shortcuts import render, redirect
from django.views import View
from django_redis import get_redis_connection

from link.models import ShortLink
from users.models import User
import secrets

# Create your views here.

# 用户注册
class RegisterView(View):
    def get(self, request):
        """渲染一个注册页面"""
        return render(request, 'register.html')

    def post(self, request):
        """处理注册请求（邮箱+验证码）"""
        # 接收表单传来的邮箱和验证码
        email=request.POST.get('email')
        code=request.POST.get('code')

        if not email or not code :
            return render(request, 'register.html', {'error': '邮箱或验证码不能为空'})

        # 校验验证码是否正确
        conn=get_redis_connection('default')
        key=f"short_link_code:{email}"
        result=conn.get(key)

        if not result:
            return render(request, 'register.html', {'error': '验证码已过期，请重新获取'})

        if result!=code:
            return render(request, 'register.html', {'error': '验证码错误'})

        # 删除验证码缓存
        conn.delete(key)

        # 校验邮箱是否已注册
        if User.objects.filter(email=email).exists():
            return render(request, 'register.html', {'error': '邮箱已注册，请直接登录'})

        # 注册用户
        try:
            user=User.objects.create_user(
                username=email,
                email=email,
                password=secrets.token_urlsafe(32)
            )
        except Exception as e:
            return render(request, 'register.html', {'error': f"注册失败：{str(e)}"})


        # 记录用户登录状态
        login(request,user)
        return redirect('index')

# 用户登录
class LoginView(View):
    def get(self, request):
        """渲染一个登录页面"""
        return render(request, 'login.html')

    def post(self,request):
        """处理登录请求（邮箱+验证码）"""
        email=request.POST.get('email')
        code=request.POST.get('code')

        if not email or not code :
            return render(request, 'login.html', {'error': '邮箱或验证码不能为空'})

        # 校验验证码是否正确
        conn=get_redis_connection('default')
        key=f"short_link_code:{email}"
        result=conn.get(key)

        if not result:
            return render(request, 'login.html', {'error': '验证码已过期，请重新获取'})

        if result!=code:
            return render(request, 'login.html', {'error': '验证码错误'})

        # 删除验证码缓存
        conn.delete(key)

        # 校验邮箱是否已注册
        if not User.objects.filter(email=email).exists():
            return render(request, 'login.html', {'error': '邮箱未注册，请先注册'})

        # 登录用户
        try:
            user=User.objects.get(email=email)
        except Exception as e:
            return render(request, 'login.html', {'error': f"登录失败：{str(e)}"})

        # 记录用户登录状态
        login(request,user)
        return redirect('index')

# 发送验证码接口

from django.http import JsonResponse
from tools.users import send_code

def send_code_view(request):
    """发送验证码接口"""
    email = request.POST.get('email')
    if not email:
        return JsonResponse({'status': 'error', 'message': '请输入邮箱地址'})

    success, message = send_code(email)
    return JsonResponse({'status': 'success' if success else 'error', 'message': message})

# 首页
class IndexView(View):
    def get(self, request):
        """展示当前用户所创建的所有短链接"""
        links = []     # 用户没有登录，也要初始化一个空列表，防止报错
        if request.user.is_authenticated:
            # 查询当前用户的短链接列表
            links = ShortLink.objects.filter(
                user=request.user,
                is_delete=False
            ).order_by('-create_time')
        return render(request, 'index.html', {'links': links})


# 退出登录
class LogoutView(View):
    def get(self, request):
        """处理退出登录请求"""
        logout(request)
        return redirect('login')
