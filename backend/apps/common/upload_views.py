from pathlib import Path
from uuid import uuid4

from django.core.files.storage import default_storage
from django.utils import timezone
from django.utils.text import get_valid_filename
from rest_framework import serializers, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


class FileUploadSerializer(serializers.Serializer):
    file = serializers.FileField()

    ALLOWED_EXTENSIONS = {
        '.pdf', '.png', '.jpg', '.jpeg', '.webp',
        '.xls', '.xlsx', '.doc', '.docx', '.csv', '.txt',
    }
    MAX_SIZE = 20 * 1024 * 1024

    def validate_file(self, file):
        suffix = Path(file.name).suffix.lower()
        if suffix not in self.ALLOWED_EXTENSIONS:
            raise serializers.ValidationError('仅支持 PDF、图片、Office、CSV 和 TXT 文件')
        if file.size > self.MAX_SIZE:
            raise serializers.ValidationError('单个文件不能超过20MB')
        return file


class FileUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = FileUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        uploaded = serializer.validated_data['file']
        safe_name = get_valid_filename(Path(uploaded.name).name)
        dated_path = timezone.localdate().strftime('%Y/%m/%d')
        storage_path = f'uploads/{dated_path}/{uuid4().hex}_{safe_name}'
        saved_path = default_storage.save(storage_path, uploaded)
        return Response({
            'name': uploaded.name,
            'path': saved_path,
            'url': default_storage.url(saved_path),
            'size': uploaded.size,
            'content_type': uploaded.content_type or 'application/octet-stream',
        }, status=status.HTTP_201_CREATED)
