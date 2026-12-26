"""
apps/accounts/models.py

Custom User model extending AbstractUser plus UserProfile.
Stores extra fields: phone, avatar, bio, email_verified flag.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models
import uuid


class User(AbstractUser):
    """Extended user model with phone, avatar, email verification."""

    ROLE_CHOICES = [
        ('general', 'General User'),
        ('event_host', 'Event Host'),
        ('creator', 'Creator / Influencer'),
        ('business', 'Business Owner / Advertiser'),
        ('admin', 'Platform Admin'),
    ]

    id = models.BigAutoField(primary_key=True)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    bio = models.TextField(blank=True)
    email_verified = models.BooleanField(default=False)
    email_verification_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    is_premium = models.BooleanField(default=False)

    # Marketplace Roles & Profile Preferences
    primary_role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='general')
    is_creator = models.BooleanField(default=False)
    is_business = models.BooleanField(default=False)
    city = models.CharField(max_length=100, blank=True, default='')
    preferred_language = models.CharField(max_length=50, blank=True, default='English')

    # Privacy & Consent Tracking
    marketing_consent = models.BooleanField(default=False)
    terms_accepted_at = models.DateTimeField(null=True, blank=True)
    deletion_requested_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Use email as the unique login identifier
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']

    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['email_verified']),
            models.Index(fields=['primary_role']),
            models.Index(fields=['is_creator', 'is_business']),
        ]

    def __str__(self):
        return f"{self.get_full_name()} <{self.email}>"

    def get_full_name(self):
        name = f"{self.first_name} {self.last_name}".strip()
        return name if name else self.username

    @property
    def avatar_url(self):
        if self.avatar:
            return self.avatar.url
        return '/static/images/default-avatar.png'

    @property
    def has_creator_role(self):
        return self.is_creator or self.primary_role == 'creator'

    @property
    def has_business_role(self):
        return self.is_business or self.primary_role == 'business'

