from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import DevicePushToken, Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'title', 'body', 'category', 'link_url', 'is_read', 'created_at']
        read_only_fields = ['id', 'title', 'body', 'category', 'link_url', 'created_at']


class NotificationListAPIView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)


class MarkNotificationReadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        notif = get_object_or_404(Notification, pk=pk, user=request.user)
        notif.is_read = True
        notif.save(update_fields=['is_read'])
        return Response({'is_read': True})


class RegisterPushTokenAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        token = str(request.data.get('token', '')).strip()
        platform = str(request.data.get('platform', 'android')).strip()
        if not token:
            return Response({'error': 'token is required.'}, status=status.HTTP_400_BAD_REQUEST)
        obj, _ = DevicePushToken.objects.update_or_create(
            token=token,
            defaults={'user': request.user, 'platform': platform if platform in ('android', 'ios', 'web') else 'android', 'is_active': True},
        )
        return Response({'registered': True, 'id': obj.pk})
