from django.urls import path
from . import api_views

urlpatterns = [
    path('categories/', api_views.CreatorCategoryListAPIView.as_view(), name='api_creator_categories'),
    path('me/', api_views.MyCreatorProfileAPIView.as_view(), name='api_creator_me'),
    path('me/dashboard/', api_views.MyCreatorDashboardAPIView.as_view(), name='api_creator_dashboard'),
    path('me/request-verification/', api_views.MyCreatorVerificationRequestAPIView.as_view(), name='api_creator_request_verification'),
    path('me/rate-cards/', api_views.MyRateCardListCreateAPIView.as_view(), name='api_creator_rate_cards'),
    path('me/rate-cards/<int:pk>/', api_views.MyRateCardDetailAPIView.as_view(), name='api_creator_rate_card_detail'),
    path('me/portfolio/', api_views.MyPortfolioListCreateAPIView.as_view(), name='api_creator_portfolio'),
    path('me/portfolio/<int:pk>/', api_views.MyPortfolioDetailAPIView.as_view(), name='api_creator_portfolio_detail'),
    path('', api_views.CreatorPublicListAPIView.as_view(), name='api_creator_list'),
    path('<slug:slug>/', api_views.CreatorPublicDetailAPIView.as_view(), name='api_creator_detail'),
]
