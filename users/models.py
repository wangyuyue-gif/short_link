from django.contrib.auth.models import AbstractUser
from django.db import models

# Create your models here.
# 【3张表】-----用户表、短链接表、点击表
# 一个用户关联多个短链接，一个短链接关联多个点击记录

# 用户表
class User(AbstractUser):
    """继承django的用户表"""
    pass