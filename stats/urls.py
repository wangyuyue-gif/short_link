from django.urls import path
from . import views

urlpatterns = [
    path('<int:shortlink_id>/', views.ShortLinkStatsView.as_view(), name='shortlink_stats'),
]