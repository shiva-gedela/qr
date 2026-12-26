"""
apps/social_accounts/models.py

Official-API-friendly Social Account linking for Creators.
IMPORTANT:
 - Never stores social media passwords or scraping credentials.
 - Explicitly distinguishes 'manual_entry' from 'official_api_verified'.
 - Never fabricates follower counts or engagement metrics.
"""

from django.db import models


class SocialAccount(models.Model):
    """Linked social media profile belonging to a CreatorProfile."""

    PLATFORM_CHOICES = [
        ('instagram', 'Instagram'),
        ('youtube', 'YouTube'),
        ('facebook', 'Facebook'),
        ('x', 'X (Twitter)'),
    ]

    METRIC_SOURCE_CHOICES = [
        ('manual_entry', 'Self-Reported / Manual Link'),
        ('official_api_verified', 'Official API Verified'),
    ]

    VERIFICATION_CHOICES = [
        ('unverified', 'Unverified'),
        ('pending', 'Pending Review'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    ]

    id = models.BigAutoField(primary_key=True)
    creator = models.ForeignKey(
        'creators.CreatorProfile',
        on_delete=models.CASCADE,
        related_name='social_accounts',
    )
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    handle = models.CharField(max_length=120, help_text='Public handle without password e.g. @hyderabadfoodie')
    profile_url = models.URLField(max_length=500, help_text='Official public profile URL')

    # Data provenance & verification
    metric_source = models.CharField(
        max_length=30,
        choices=METRIC_SOURCE_CHOICES,
        default='manual_entry',
    )
    verification_status = models.CharField(
        max_length=20,
        choices=VERIFICATION_CHOICES,
        default='unverified',
    )
    external_account_id = models.CharField(
        max_length=150,
        blank=True,
        help_text='Provider account ID returned only by official OAuth APIs',
    )

    # Metrics (nullable so missing metrics are never fabricated)
    followers_count = models.PositiveBigIntegerField(null=True, blank=True)
    engagement_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Percentage e.g. 4.25 (only when available)',
    )
    avg_views = models.PositiveBigIntegerField(null=True, blank=True)
    last_synced_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'social_accounts'
        verbose_name = 'Social Account'
        verbose_name_plural = 'Social Accounts'
        unique_together = ('creator', 'platform', 'handle')
        ordering = ['platform', '-followers_count']
        indexes = [
            models.Index(fields=['creator', 'platform']),
            models.Index(fields=['verification_status', 'metric_source']),
            models.Index(fields=['platform', 'followers_count']),
        ]

    def __str__(self):
        return f"{self.get_platform_display()} ({self.handle}) - {self.get_metric_source_display()}"

    @property
    def is_api_verified(self):
        return self.metric_source == 'official_api_verified' and self.verification_status == 'verified'


class SocialMetricSnapshot(models.Model):
    """Historical metrics snapshot for tracking authorized growth over time."""

    id = models.BigAutoField(primary_key=True)
    social_account = models.ForeignKey(
        SocialAccount,
        on_delete=models.CASCADE,
        related_name='metric_snapshots',
    )
    followers_count = models.PositiveBigIntegerField(null=True, blank=True)
    engagement_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    avg_views = models.PositiveBigIntegerField(null=True, blank=True)
    metric_source = models.CharField(
        max_length=30,
        choices=SocialAccount.METRIC_SOURCE_CHOICES,
        default='manual_entry',
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'social_metric_snapshots'
        verbose_name = 'Social Metric Snapshot'
        verbose_name_plural = 'Social Metric Snapshots'
        ordering = ['-recorded_at']
