from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.creator_dashboard, name='creator_dashboard'),
    path('onboarding/', views.creator_profile_edit, name='creator_onboarding'),
    path('profile/edit/', views.creator_profile_edit, name='creator_profile_edit'),
    path('social-accounts/', views.creator_social_accounts, name='creator_social_accounts'),
    path('social-accounts/<int:pk>/delete/', views.creator_social_account_delete, name='creator_social_account_delete'),
    path('rate-cards/', views.creator_rate_cards, name='creator_rate_cards'),
    path('rate-cards/<int:pk>/delete/', views.creator_rate_card_delete, name='creator_rate_card_delete'),
    path('portfolio/', views.creator_portfolio, name='creator_portfolio'),
    path('portfolio/<int:pk>/delete/', views.creator_portfolio_delete, name='creator_portfolio_delete'),
    path('request-verification/', views.creator_request_verification, name='creator_request_verification'),
    path('<slug:slug>/', views.creator_public_profile, name='creator_public_profile'),
]
