# celery 配置
import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'short_link.settings')

app = Celery('short_link')

# 从 Django settings 中读取配置，CELERY_ 前缀的都会自动加载
app.config_from_object('django.conf:settings', namespace='CELERY')

# 自动发现所有 app 下的 tasks.py
app.autodiscover_tasks()