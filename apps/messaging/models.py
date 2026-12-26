from django.conf import settings
from django.db import models


class MessageThread(models.Model):
    """Scoped 1:1 messaging thread attached to a CollaborationRequest."""

    id = models.BigAutoField(primary_key=True)
    collaboration = models.OneToOneField(
        'collaborations.CollaborationRequest',
        on_delete=models.CASCADE,
        related_name='message_thread',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'messaging_threads'
        ordering = ['-updated_at']


class Message(models.Model):
    """Individual message within a collaboration thread."""

    id = models.BigAutoField(primary_key=True)
    thread = models.ForeignKey(MessageThread, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_messages')
    body = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'messaging_messages'
        ordering = ['created_at']
