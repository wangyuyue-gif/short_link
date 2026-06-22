from django.urls import path
from . import views


urlpatterns = [
    path('create/', views.CreateShortLinkView.as_view(), name='create_short_link'),        # 创建短链接
    path('<str:short_url>/', views.ShortLinkRedirectView.as_view(), name='redirect_short_link'), # 重定向短链接
    path('<int:shortlink_id>/toggle/', views.LinkStatusToggleView.as_view(), name='toggle_link_status'), # 切换短链接状态
    path('<int:shortlink_id>/delete/', views.LinkDeleteView.as_view(), name='delete_link'), # 删除短链接
]
