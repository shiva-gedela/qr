from django.urls import path
from . import api_views

urlpatterns = [
    path('me/', api_views.MyAnalyticsAPIView.as_view(), name='api_analytics_me'),
]
