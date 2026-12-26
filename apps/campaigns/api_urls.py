from django.urls import path
from . import api_views

urlpatterns = [
    path('marketplace/', api_views.PublicCampaignMarketplaceAPIView.as_view(), name='api_campaign_marketplace'),
    path('', api_views.MyCampaignListCreateAPIView.as_view(), name='api_campaigns_list_create'),
    path('<int:pk>/', api_views.MyCampaignDetailAPIView.as_view(), name='api_campaign_detail'),
]
