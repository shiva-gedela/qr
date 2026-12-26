from django.urls import path
from . import api_views

urlpatterns = [
    path('creators/', api_views.MarketplaceCreatorSearchAPIView.as_view(), name='api_marketplace_creators'),
    path('featured/', api_views.MarketplaceFeaturedAPIView.as_view(), name='api_marketplace_featured'),
    path('saved/', api_views.SavedCreatorListAPIView.as_view(), name='api_marketplace_saved'),
    path('creators/<int:creator_id>/toggle-save/', api_views.ToggleSaveCreatorAPIView.as_view(), name='api_marketplace_toggle_save'),
]
