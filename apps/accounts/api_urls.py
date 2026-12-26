"""
apps/accounts/api_urls.py - REST API URL patterns for accounts.
"""

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView
from . import api_views

urlpatterns = [
    # Direct routes (backward-compatible)
    path('login/', api_views.LoginAPIView.as_view(), name='api_login_direct'),
    path('register/', api_views.RegisterAPIView.as_view(), name='api_register_direct'),
    path('profile/', api_views.ProfileAPIView.as_view(), name='api_profile_direct'),
    path('logout/', api_views.LogoutAPIView.as_view(), name='api_logout_direct'),

    # Namespaced auth routes
    path('auth/register/', api_views.RegisterAPIView.as_view(), name='api_register'),
    path('auth/login/', api_views.LoginAPIView.as_view(), name='api_login'),
    path('auth/logout/', api_views.LogoutAPIView.as_view(), name='api_logout'),
    path('auth/profile/', api_views.ProfileAPIView.as_view(), name='api_profile'),
    path('auth/roles/', api_views.RoleManagementAPIView.as_view(), name='api_roles'),
    path('auth/request-deletion/', api_views.RequestAccountDeletionAPIView.as_view(), name='api_request_deletion'),

    # JWT Authentication routes
    path('auth/jwt/token/', api_views.QRouteXTokenObtainPairView.as_view(), name='api_jwt_token_obtain'),
    path('auth/jwt/refresh/', TokenRefreshView.as_view(), name='api_jwt_token_refresh'),
    path('auth/jwt/verify/', TokenVerifyView.as_view(), name='api_jwt_token_verify'),
]
