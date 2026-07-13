from uuid import uuid4

from django.utils import timezone


def generate_business_no(prefix):
    """生成可读且低碰撞的业务编号；正式编码规则接入前作为统一后端兜底。"""
    timestamp = timezone.localtime().strftime('%Y%m%d%H%M%S')
    return f'{prefix}-{timestamp}-{uuid4().hex[:6].upper()}'
