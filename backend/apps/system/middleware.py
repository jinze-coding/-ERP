import json
import logging
import time


logger = logging.getLogger(__name__)


class OperationLogMiddleware:
    """记录 API 写操作，同时避免把密码、Token 或文件内容写入日志。"""

    tracked_methods = {'POST', 'PUT', 'PATCH', 'DELETE'}
    sensitive_markers = {
        'password', 'passwd', 'secret', 'token', 'access', 'refresh',
        'authorization', 'bank_account', 'bank_card', 'id_card',
    }
    max_body_length = 4000

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        should_log = (
            request.path.startswith('/api/')
            and request.method.upper() in self.tracked_methods
        )
        started_at = time.monotonic()
        request_summary = self._request_summary(request) if should_log else ''
        response = self.get_response(request)

        if should_log:
            self._write_log(request, response, request_summary, started_at)
        return response

    @classmethod
    def _is_sensitive(cls, key):
        normalized = str(key).lower()
        return any(marker in normalized for marker in cls.sensitive_markers)

    @classmethod
    def _sanitize(cls, value):
        if isinstance(value, dict):
            return {
                key: ('***' if cls._is_sensitive(key) else cls._sanitize(item))
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [cls._sanitize(item) for item in value]
        return value

    def _request_summary(self, request):
        content_type = (request.content_type or '').lower()
        if not request.body:
            return ''
        if 'application/json' not in content_type:
            return f'<{content_type or "request body"} omitted>'
        try:
            payload = json.loads(request.body.decode(request.encoding or 'utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return '<invalid json omitted>'
        summary = json.dumps(self._sanitize(payload), ensure_ascii=False, separators=(',', ':'))
        if len(summary) > self.max_body_length:
            return f'{summary[:self.max_body_length]}...<truncated>'
        return summary

    @staticmethod
    def _client_ip(request):
        return request.META.get('REMOTE_ADDR') or None

    def _write_log(self, request, response, request_summary, started_at):
        from .models import OperationLog

        user = getattr(request, 'user', None)
        authenticated_user = user if user and user.is_authenticated else None
        try:
            OperationLog.objects.create(
                user=authenticated_user,
                username=authenticated_user.get_username() if authenticated_user else 'anonymous',
                method=request.method.upper(),
                path=request.path[:300],
                ip_address=self._client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                request_body=request_summary,
                response_status=response.status_code,
                duration_ms=max(0, round((time.monotonic() - started_at) * 1000)),
                error_message=response.reason_phrase if response.status_code >= 400 else '',
            )
        except Exception:  # pragma: no cover - 审计失败不应覆盖原始业务响应
            logger.exception('Failed to persist operation log for %s %s', request.method, request.path)
