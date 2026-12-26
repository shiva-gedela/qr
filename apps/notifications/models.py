from django.conf import settings
from django.db import models


class Notification(models.Model):
    """In-app notification inbox item."""

    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=150)
    body = models.TextField(blank=True)
    category = models.CharField(max_length=40, default='general')
    link_url = models.CharField(max_length=300, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_notifications'
        ordering = ['-created_at']


class DevicePushToken(models.Model):
    """FCM / APNs push token registration for Flutter mobile clients."""

    PLATFORM_CHOICES = [('android', 'Android'), ('ios', 'iOS'), ('web', 'Web')]

    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='push_tokens')
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES, default='android')
    token = models.CharField(max_length=255, unique=True)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'device_push_tokens'
