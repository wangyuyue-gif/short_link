from django.contrib.auth.models import AbstractUser
from django.db import models

# Create your models here.
# 【3张表】-----用户表、短链接表、点击表
# 一个用户关联多个短链接，一个短链接关联多个点击记录

from users.models import User

# 基类
class BaseModel(models.Model):
    create_time = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    update_time = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    is_delete = models.BooleanField(default=False, verbose_name="是否删除")

    class Meta:
        abstract = True

# 短链接表
class ShortLink(BaseModel):
    """短链接表"""
    original_url = models.CharField(max_length=2000, verbose_name="原始URL")
    # 短码在表里是唯一的。不能出现多个短码指向同一个长码。加索引加速查询
    short_url = models.CharField(max_length=50, unique=True,db_index=True,verbose_name="短链接")
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="用户")
    is_active = models.BooleanField(default=True, verbose_name="是否启用")

    original_title = models.CharField(max_length=255,default="",blank=True, verbose_name="原始网页的标题")
    click_count = models.IntegerField(default=0, verbose_name="点击次数")

# 点击记录表
class ClickLog(BaseModel):
    """点击记录表"""
    shortlink = models.ForeignKey(ShortLink, on_delete=models.CASCADE, related_name='clicks')
    clicked_at = models.DateTimeField(auto_now_add=True, verbose_name="点击时间")
    ip_address = models.GenericIPAddressField(null=True, blank=True,verbose_name="IP地址")
    user_agent = models.TextField(blank=True, default='',verbose_name="用户代理")
    referer = models.URLField(max_length=2000, blank=True, default='',verbose_name="来源URL")

    # 下面两个是从 user_agent 解析出来的，方便直接查
    device_type = models.CharField(max_length=20, blank=True, default='',verbose_name="设备类型")
    browser = models.CharField(max_length=50, blank=True, default='',verbose_name="浏览器")
