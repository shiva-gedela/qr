"""
apps/creators/models.py

Models for Creator/Influencer profiles, categories, promotional rate cards,
and portfolio showcase items.
Tables:
 - creator_categories
 - creator_profiles
 - creator_rate_cards
 - creator_portfolio_items
"""

import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.urls import reverse
from django.utils.text import slugify


class CreatorCategory(models.Model):
    """Content niches for influencer discovery & filtering."""

    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=60, default='bi-stars', help_text='Bootstrap icon class')
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'creator_categories'
        verbose_name = 'Creator Category'
        verbose_name_plural = 'Creator Categories'
        ordering = ['order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class CreatorProfile(models.Model):
    """Public and dashboard profile for a QRouteX creator/influencer."""

    AVAILABILITY_CHOICES = [
        ('available', 'Available for Collaborations'),
        ('busy', 'Limited Availability'),
        ('unavailable', 'Currently Unavailable'),
    ]

    VERIFICATION_CHOICES = [
        ('unverified', 'Unverified'),
        ('pending', 'Pending Review'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    ]

    id = models.BigAutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='creator_profile',
    )

    display_name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    tagline = models.CharField(max_length=220, blank=True)
    bio = models.TextField(blank=True)
    profile_image = models.ImageField(upload_to='creators/avatars/', blank=True, null=True)
    cover_image = models.ImageField(upload_to='creators/covers/', blank=True, null=True)

    categories = models.ManyToManyField(CreatorCategory, related_name='creators', blank=True)

    # Location & audience
    city = models.CharField(max_length=100, default='Hyderabad')
    state = models.CharField(max_length=100, default='Telangana')
    country = models.CharField(max_length=100, default='India')
    audience_locations = models.JSONField(default=list, blank=True, help_text='Top audience cities/regions')
    languages = models.JSONField(default=list, blank=True, help_text='Content languages e.g. ["English", "Telugu", "Hindi"]')

    # Status & moderation (verification is admin-controlled)
    availability_status = models.CharField(max_length=20, choices=AVAILABILITY_CHOICES, default='available')
    verification_status = models.CharField(max_length=20, choices=VERIFICATION_CHOICES, default='unverified')
    verification_notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    allow_public_indexing = models.BooleanField(
        default=True,
        help_text='Allow search engines to index this creator profile page (user consent).',
    )

    # Denormalized performance counters (updated by server-side workflows only)
    rating_avg = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal('0.00'))
    review_count = models.PositiveIntegerField(default=0)
    completed_campaigns_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'creator_profiles'
        verbose_name = 'Creator Profile'
        verbose_name_plural = 'Creator Profiles'
        ordering = ['-is_featured', '-verification_status', '-created_at']
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['city', 'is_active']),
            models.Index(fields=['verification_status', 'is_featured']),
            models.Index(fields=['availability_status']),
        ]

    def __str__(self):
        return f"{self.display_name} ({self.city})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.display_name)[:140] or f'creator-{uuid.uuid4().hex[:8]}'
            slug = base
            counter = 1
            while CreatorProfile.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('creator_public_profile', kwargs={'slug': self.slug})

    @property
    def is_verified(self):
        return self.verification_status == 'verified'

    @property
    def profile_image_url(self):
        if self.profile_image:
            return self.profile_image.url
        return self.user.avatar_url

    @property
    def starting_price(self):
        active_card = self.rate_cards.filter(is_active=True).order_by('price').first()
        return active_card.price if active_card else None

    @property
    def total_reported_followers(self):
        total = 0
        for acc in self.social_accounts.all():
            if acc.followers_count:
                total += acc.followers_count
        return total

    @property
    def has_verified_social_metrics(self):
        return self.social_accounts.filter(metric_source='official_api_verified').exists()


class CreatorRateCard(models.Model):
    """Promotional service pricing set by a creator."""

    SERVICE_TYPES = [
        ('instagram_story', 'Instagram Story'),
        ('instagram_reel', 'Instagram Reel'),
        ('instagram_post', 'Instagram Post'),
        ('youtube_shorts', 'YouTube Shorts'),
        ('youtube_video', 'YouTube Video'),
        ('facebook_post', 'Facebook Post'),
        ('x_post', 'X (Twitter) Post'),
        ('custom', 'Custom Promotion'),
    ]

    id = models.BigAutoField(primary_key=True)
    creator = models.ForeignKey(
        CreatorProfile,
        on_delete=models.CASCADE,
        related_name='rate_cards',
    )
    service_type = models.CharField(max_length=30, choices=SERVICE_TYPES)
    title = models.CharField(max_length=150, blank=True, help_text='Optional custom label')
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='INR')
    turnaround_days = models.PositiveIntegerField(default=3)
    revisions_included = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'creator_rate_cards'
        verbose_name = 'Creator Rate Card'
        verbose_name_plural = 'Creator Rate Cards'
        ordering = ['price', 'service_type']
        indexes = [
            models.Index(fields=['creator', 'is_active']),
            models.Index(fields=['service_type', 'price']),
        ]

    def __str__(self):
        label = self.title or self.get_service_type_display()
        return f"{self.creator.display_name} - {label} (₹{self.price:,.0f})"

    @property
    def display_title(self):
        return self.title or self.get_service_type_display()


class CreatorPortfolioItem(models.Model):
    """Previous campaign/promotion work showcased by a creator."""

    PLATFORM_CHOICES = [
        ('instagram', 'Instagram'),
        ('youtube', 'YouTube'),
        ('facebook', 'Facebook'),
        ('x', 'X (Twitter)'),
        ('other', 'Other'),
    ]

    id = models.BigAutoField(primary_key=True)
    creator = models.ForeignKey(
        CreatorProfile,
        on_delete=models.CASCADE,
        related_name='portfolio_items',
    )
    title = models.CharField(max_length=180)
    brand_name = models.CharField(max_length=150, blank=True)
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES, default='instagram')
    content_url = models.URLField(max_length=500, blank=True)
    thumbnail = models.ImageField(upload_to='creators/portfolio/', blank=True, null=True)
    description = models.TextField(blank=True)
    result_summary = models.CharField(max_length=250, blank=True, help_text='e.g. Self-reported reach/engagement summary')
    is_manual_metric = models.BooleanField(default=True, help_text='True when metrics are self-reported rather than API-verified')
    is_highlighted = models.BooleanField(default=False)
    published_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'creator_portfolio_items'
        verbose_name = 'Creator Portfolio Item'
        verbose_name_plural = 'Creator Portfolio Items'
        ordering = ['-is_highlighted', '-published_date', '-created_at']
        indexes = [
            models.Index(fields=['creator', 'is_highlighted']),
        ]

    def __str__(self):
        return f"{self.title} ({self.creator.display_name})"
