from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),  # 注册接口
    path('login/', views.LoginView.as_view(), name='login'),  # 登录接口
    path('send_code/', views.send_code_view, name='send_code'),  # 发送验证码接口
    path('logout/', views.LogoutView.as_view(), name='logout'),  # 退出登录接口
]