"""
apps/accounts/serializers.py - DRF serializers for accounts.
"""

from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import authenticate
from .models import User

SELF_ASSIGNABLE_ROLES = ('general', 'event_host', 'creator', 'business')


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user data returned and safely updated by API."""

    full_name = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()
    has_creator_role = serializers.BooleanField(read_only=True)
    has_business_role = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'email', 'username', 'first_name', 'last_name',
            'full_name', 'phone', 'bio', 'avatar_url',
            'email_verified', 'is_premium',
            'primary_role', 'is_creator', 'is_business',
            'has_creator_role', 'has_business_role',
            'city', 'preferred_language',
            'marketing_consent', 'terms_accepted_at',
            'deletion_requested_at', 'created_at',
        ]
        read_only_fields = [
            'id', 'email', 'email_verified', 'is_premium',
            'primary_role', 'is_creator', 'is_business',
            'terms_accepted_at', 'deletion_requested_at', 'created_at',
        ]

    def get_full_name(self, obj):
        return obj.get_full_name()

    def get_avatar_url(self, obj):
        return obj.avatar_url


class RegisterSerializer(serializers.ModelSerializer):
    """Serializer for user registration via API (supports marketplace role selection)."""

    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True, required=False, default='')
    role = serializers.ChoiceField(
        choices=[(r, r) for r in SELF_ASSIGNABLE_ROLES],
        required=False,
        default='general',
        write_only=True,
    )
    accept_terms = serializers.BooleanField(required=False, default=False, write_only=True)

    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'email', 'phone', 'city',
            'preferred_language', 'password', 'confirm_password',
            'role', 'marketing_consent', 'accept_terms',
        ]

    def validate_email(self, value):
        cleaned = value.strip().lower()
        if User.objects.filter(email=cleaned).exists():
            raise serializers.ValidationError("Email already registered.")
        return cleaned

    def validate(self, data):
        confirm = data.get('confirm_password')
        if confirm and data['password'] != confirm:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        return data

    def create(self, validated_data):
        validated_data.pop('confirm_password', None)
        role = validated_data.pop('role', 'general')
        accept_terms = validated_data.pop('accept_terms', False)
        if role not in SELF_ASSIGNABLE_ROLES:
            role = 'general'

        email = validated_data['email']
        base = email.split('@')[0]
        username = base
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base}{counter}"
            counter += 1

        user = User.objects.create_user(
            username=username,
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            phone=validated_data.get('phone', ''),
            city=validated_data.get('city', ''),
            preferred_language=validated_data.get('preferred_language', 'English'),
            marketing_consent=validated_data.get('marketing_consent', False),
            primary_role=role,
            is_creator=(role == 'creator'),
            is_business=(role == 'business'),
            terms_accepted_at=timezone.now() if accept_terms else None,
        )
        return user


class RoleUpdateSerializer(serializers.Serializer):
    """Safely enable creator/business roles or switch active primary_role (never allows admin escalation)."""

    primary_role = serializers.ChoiceField(choices=[(r, r) for r in SELF_ASSIGNABLE_ROLES], required=False)
    is_creator = serializers.BooleanField(required=False)
    is_business = serializers.BooleanField(required=False)

    def update(self, instance, validated_data):
        if 'is_creator' in validated_data:
            instance.is_creator = validated_data['is_creator']
        if 'is_business' in validated_data:
            instance.is_business = validated_data['is_business']
        if 'primary_role' in validated_data:
            new_role = validated_data['primary_role']
            instance.primary_role = new_role
            if new_role == 'creator':
                instance.is_creator = True
            elif new_role == 'business':
                instance.is_business = True
        instance.save(update_fields=['primary_role', 'is_creator', 'is_business', 'updated_at'])
        return instance


class LoginSerializer(serializers.Serializer):
    """Serializer for email/password login via API."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(username=data['email'].lower(), password=data['password'])
        if not user:
            raise serializers.ValidationError("Invalid email or password.")
        if not user.is_active:
            raise serializers.ValidationError("Account is disabled.")
        data['user'] = user
        return data


class QRouteXTokenObtainPairSerializer(TokenObtainPairSerializer):
    """JWT login serializer returning access/refresh tokens plus user profile and roles."""

    username_field = User.USERNAME_FIELD

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['email'] = user.email
        token['primary_role'] = user.primary_role
        token['is_creator'] = user.is_creator
        token['is_business'] = user.is_business
        return token

    def validate(self, attrs):
        # Normalize email casing
        if self.username_field in attrs and isinstance(attrs[self.username_field], str):
            attrs[self.username_field] = attrs[self.username_field].strip().lower()
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data

