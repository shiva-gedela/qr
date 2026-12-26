from django.urls import path
from . import api_views

urlpatterns = [
    path('', api_views.NotificationListAPIView.as_view(), name='api_notifications_list'),
    path('<int:pk>/read/', api_views.MarkNotificationReadAPIView.as_view(), name='api_notification_read'),
    path('push-token/', api_views.RegisterPushTokenAPIView.as_view(), name='api_push_token_register'),
]
