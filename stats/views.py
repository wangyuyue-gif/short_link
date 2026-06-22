import json
from datetime import timedelta,date

from django.db.models import Count
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.shortcuts import render
from django.views import View

from link.models import ShortLink, ClickLog


# Create your views here.

# 点链接统计详情
class ShortLinkStatsView(View):
    def get(self,request,shortlink_id):
        """提供短链接的基本信息，每日点击趋势，来源统计，设备分布，浏览器分布"""
        try:
            shortlink = ShortLink.objects.get(id=shortlink_id)
        except ShortLink.DoesNotExist:
            return HttpResponse("短链接不存在", status=404)

        # 只有创建者才能访问统计详情
        if shortlink.user != request.user:
            return HttpResponse("无权访问", status=403)

        # 查询基本信息
        short_url=shortlink.short_url          # 短码
        original_url=shortlink.original_url    # 原始长网址
        click_count=shortlink.click_count      # 点击总次数
        create_time=shortlink.create_time      # 创建时间
        full_url=request.build_absolute_uri('/link/' + short_url)  # 完整短链接

        # 每日点击趋势
        # 数组1：日期 ["2025-06-01", "2025-06-02", ...]（最近 30 天）
        # 数组2：点击次数 [100, 150, 200, ...]（与日期对应）
        end_date=date.today()
        start_date=end_date - timedelta(days=30)
        qs = (
            ClickLog.objects.filter(
                shortlink=shortlink,
                clicked_at__date__gte=start_date,
                clicked_at__date__lte=end_date,
            )
            .annotate(day=TruncDate('clicked_at'))
            .values('day')
            .annotate(count=Count('id'))
            .order_by('day')
        )
        # 转成字典 {"2025-06-01": 5, ...}
        count_map = {item['day'].isoformat(): item['count'] for item in qs}

        # 生成连续日期并补零
        dates_list = []
        counts_list = []
        current = start_date
        while current <= end_date:
            date_str = current.isoformat()
            dates_list.append(date_str)
            counts_list.append(count_map.get(date_str, 0))
            current += timedelta(days=1)

        # 来源统计（排除空来源）
        # 列表 [(referer, count), ...]
        referers=ClickLog.objects.filter(shortlink=shortlink).exclude(referer='').values('referer').annotate(count=Count('id')).order_by('-count')
        referers=list(referers)

        # 设备分布
        # 列表 [(device_type, count), ...]
        devices=ClickLog.objects.filter(shortlink=shortlink).values('device_type').annotate(count=Count('id')).order_by('-count')
        devices=list(devices)

        # 浏览器分布
        # 列表 [(browser, count), ...]
        browsers=ClickLog.objects.filter(shortlink=shortlink).values('browser').annotate(count=Count('id')).order_by('-count')
        browsers=list(browsers)

        context={
            "short_url":short_url,
            "original_url":original_url,
            "click_count":click_count,
            "create_time":create_time,
            "full_url":full_url,

            "dates_list":json.dumps(dates_list),
            "counts_list":json.dumps(counts_list),

            "referers":json.dumps(referers),
            "devices":json.dumps(devices),
            "browsers":json.dumps(browsers),
        }

        return render(request,'stats.html',context=context)










