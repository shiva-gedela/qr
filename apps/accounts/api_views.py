"""
apps/accounts/api_views.py - REST API views for authentication.
Used by the Flutter mobile app.
"""

from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.contrib.auth import login, logout
from django.utils.decorators import method_decorator
from django_ratelimit.decorators import ratelimit
from rest_framework.authtoken.models import Token
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.subscriptions.models import AuditLog
from .serializers import (
    UserSerializer,
    RegisterSerializer,
    LoginSerializer,
    RoleUpdateSerializer,
    QRouteXTokenObtainPairSerializer,
)


def _issue_jwt_pair(user):
    refresh = RefreshToken.for_user(user)
    refresh['email'] = user.email
    refresh['primary_role'] = user.primary_role
    refresh['is_creator'] = user.is_creator
    refresh['is_business'] = user.is_business
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
    }


class RegisterAPIView(APIView):
    """POST /api/auth/register/ - Register a new user (returns both legacy DRF token and JWT pair)."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            token, _ = Token.objects.get_or_create(user=user)
            jwt_pair = _issue_jwt_pair(user)
            AuditLog.objects.create(
                user=user,
                action='USER_REGISTER',
                resource_type='User',
                resource_id=str(user.pk),
                ip_address=request.META.get('REMOTE_ADDR', ''),
                details=f"Registered via API with role={user.primary_role}",
            )
            return Response(
                {
                    'message': 'Registration successful.',
                    'token': token.key,
                    'access': jwt_pair['access'],
                    'refresh': jwt_pair['refresh'],
                    'user': UserSerializer(user).data,
                },
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@method_decorator(ratelimit(key='ip', rate='10/m', method='POST', block=True), name='dispatch')
class LoginAPIView(APIView):
    """POST /api/auth/login/ - Login and start session (returns both legacy DRF token and JWT pair)."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            token, _ = Token.objects.get_or_create(user=user)
            jwt_pair = _issue_jwt_pair(user)
            return Response(
                {
                    'message': 'Login successful.',
                    'token': token.key,
                    'access': jwt_pair['access'],
                    'refresh': jwt_pair['refresh'],
                    'user': UserSerializer(user).data,
                },
                status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@method_decorator(ratelimit(key='ip', rate='10/m', method='POST', block=True), name='dispatch')
class QRouteXTokenObtainPairView(TokenObtainPairView):
    """POST /api/auth/jwt/token/ - Obtain JWT access & refresh tokens."""

    serializer_class = QRouteXTokenObtainPairSerializer


class LogoutAPIView(APIView):
    """POST /api/auth/logout/ - End the current session and optionally blacklist a JWT refresh token."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        refresh_token = request.data.get('refresh')
        if refresh_token:
            try:
                RefreshToken(refresh_token).blacklist()
            except Exception:
                pass
        logout(request)
        return Response({'message': 'Logged out successfully.'}, status=status.HTTP_200_OK)


class ProfileAPIView(APIView):
    """GET/PATCH /api/auth/profile/ - Get or update profile."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RoleManagementAPIView(APIView):
    """GET/PATCH /api/auth/roles/ - Inspect or switch user's marketplace roles (creator/business)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response({
            'primary_role': user.primary_role,
            'is_creator': user.is_creator,
            'is_business': user.is_business,
            'has_creator_role': user.has_creator_role,
            'has_business_role': user.has_business_role,
        })

    def patch(self, request):
        serializer = RoleUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        user = serializer.update(request.user, serializer.validated_data)
        AuditLog.objects.create(
            user=user,
            action='ROLE_UPDATED',
            resource_type='User',
            resource_id=str(user.pk),
            ip_address=request.META.get('REMOTE_ADDR', ''),
            details=f"Updated roles: primary_role={user.primary_role}, is_creator={user.is_creator}, is_business={user.is_business}",
        )
        return Response(UserSerializer(user).data)


class RequestAccountDeletionAPIView(APIView):
    """POST /api/auth/request-deletion/ - Record privacy-compliant account deletion request."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        reason = str(request.data.get('reason', '')).strip()[:500]
        user.deletion_requested_at = timezone.now()
        user.save(update_fields=['deletion_requested_at', 'updated_at'])
        AuditLog.objects.create(
            user=user,
            action='ACCOUNT_DELETION_REQUEST',
            resource_type='User',
            resource_id=str(user.pk),
            ip_address=request.META.get('REMOTE_ADDR', ''),
            details=f"Account deletion requested. Reason: {reason or 'Not provided'}",
        )
        return Response({
            'message': 'Your account deletion request has been recorded. Our team will process it per our privacy policy.',
            'deletion_requested_at': user.deletion_requested_at,
        }, status=status.HTTP_200_OK)

