from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase


class FileUploadApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('uploader', password='safe-test-password')
        self.client.force_authenticate(self.user)
        self.media_dir = TemporaryDirectory()
        self.settings_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.settings_override.enable()

    def tearDown(self):
        self.settings_override.disable()
        self.media_dir.cleanup()

    def test_authenticated_user_can_upload_supported_file(self):
        uploaded = SimpleUploadedFile('quality-report.pdf', b'%PDF-1.4 test', content_type='application/pdf')
        response = self.client.post('/api/files/', {'file': uploaded}, format='multipart')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['name'], 'quality-report.pdf')
        self.assertTrue(Path(self.media_dir.name, response.data['path']).exists())

    def test_rejects_unsupported_extension(self):
        uploaded = SimpleUploadedFile('payload.exe', b'not allowed')
        response = self.client.post('/api/files/', {'file': uploaded}, format='multipart')
        self.assertEqual(response.status_code, 400)

