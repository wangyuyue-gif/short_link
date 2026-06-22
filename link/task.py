# celery异步任务
from celery import shared_task
from user_agents import parse

from link.models import ClickLog, ShortLink
import logging

logger = logging.getLogger(__name__)

# 记录点击日志
@shared_task
def record_click_log(shortlink_id, ip_address, user_agent_string, referer):
    """
    异步记录一次点击日志
    :param shortlink_id: ShortLink 的主键 id
    :param ip_address: 访问者 IP 地址
    :param user_agent_string: 原始 User-Agent 字符串
    :param referer: 来源 URL，可能为空字符串
    """
    try:
        shortlink=ShortLink.objects.get(id=shortlink_id)
    except ShortLink.DoesNotExist:
        return

    # 解析 user_agent_string，提取 device_type 和 browser
    ua = parse(user_agent_string)
    # 设备类型：Mobile / Tablet / PC
    if ua.is_mobile:
        device_type = 'Mobile'
    elif ua.is_tablet:
        device_type = 'Tablet'
    else:
        device_type = 'Desktop'

    # 浏览器
    browser = f"{ua.browser.family} {ua.browser.version_string}".strip()

    ClickLog.objects.create(
        shortlink=shortlink,
        ip_address=ip_address,
        user_agent=user_agent_string,
        referer=referer,
        device_type=device_type,
        browser=browser,
    )
    logger.info(f"记录点击日志，shortlink_id={shortlink_id}")
    logger.info(f"记录点击日志，ip_address={ip_address}")
    logger.info(f"记录点击日志，user_agent_string={user_agent_string}")
    logger.info(f"记录点击日志，referer={referer}")
    logger.info(f"记录点击日志，device_type={device_type}")
    logger.info(f"记录点击日志，browser={browser}")


