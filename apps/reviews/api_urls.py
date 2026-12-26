from django.urls import path
from . import api_views

urlpatterns = [
    path('', api_views.ReviewListCreateAPIView.as_view(), name='api_reviews_list_create'),
]
