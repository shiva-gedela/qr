from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.collaborations.models import CollaborationRequest
from .models import Message, MessageThread


class MessageSerializer(serializers.ModelSerializer):
    sender_email = serializers.CharField(source='sender.email', read_only=True)
    sender_name = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ['id', 'thread', 'sender', 'sender_email', 'sender_name', 'body', 'is_read', 'created_at']
        read_only_fields = ['id', 'thread', 'sender', 'is_read', 'created_at']

    def get_sender_name(self, obj):
        return obj.sender.get_full_name()


class ThreadMessagesAPIView(APIView):
    """GET/POST /api/messaging/collaboration/<collab_id>/ - Participant-only messages."""

    permission_classes = [permissions.IsAuthenticated]

    def _get_collab(self, user, collab_id):
        return get_object_or_404(
            CollaborationRequest.objects.select_related('campaign__business', 'creator'),
            Q(campaign__business__owner=user) | Q(creator__user=user),
            pk=collab_id,
        )

    def get(self, request, collab_id):
        collab = self._get_collab(request.user, collab_id)
        thread, _ = MessageThread.objects.get_or_create(collaboration=collab)
        thread.messages.exclude(sender=request.user).update(is_read=True)
        return Response(MessageSerializer(thread.messages.select_related('sender'), many=True).data)

    def post(self, request, collab_id):
        collab = self._get_collab(request.user, collab_id)
        body = str(request.data.get('body', '')).strip()
        if not body:
            return Response({'error': 'Message body is required.'}, status=status.HTTP_400_BAD_REQUEST)
        thread, _ = MessageThread.objects.get_or_create(collaboration=collab)
        msg = Message.objects.create(thread=thread, sender=request.user, body=body[:2000])
        thread.save(update_fields=['updated_at'])
        return Response(MessageSerializer(msg).data, status=status.HTTP_201_CREATED)
