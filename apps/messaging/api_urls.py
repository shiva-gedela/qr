from django.urls import path
from . import api_views

urlpatterns = [
    path('collaboration/<int:collab_id>/', api_views.ThreadMessagesAPIView.as_view(), name='api_messaging_thread'),
]
