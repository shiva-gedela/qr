from django.urls import path
from . import api_views

urlpatterns = [
    path('', api_views.SocialAccountListCreateAPIView.as_view(), name='api_social_accounts_list_create'),
    path('<int:pk>/', api_views.SocialAccountDetailAPIView.as_view(), name='api_social_accounts_detail'),
]
