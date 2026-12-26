import uuid
from django.db import models
from django.utils.text import slugify


class Campaign(models.Model):
    """Influencer marketing campaign created by a Business Owner / Advertiser."""

    PLATFORM_CHOICES = [
        ('instagram', 'Instagram'),
        ('youtube', 'YouTube'),
        ('facebook', 'Facebook'),
        ('x', 'X (Twitter)'),
        ('multi', 'Multiple Platforms'),
    ]

    CONTENT_TYPE_CHOICES = [
        ('instagram_story', 'Instagram Story'),
        ('instagram_reel', 'Instagram Reel'),
        ('instagram_post', 'Instagram Post'),
        ('youtube_shorts', 'YouTube Shorts'),
        ('youtube_video', 'YouTube Video'),
        ('facebook_post', 'Facebook Post'),
        ('x_post', 'X (Twitter) Post'),
        ('custom', 'Custom Promotion'),
    ]

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('open', 'Open for Creators'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    MODERATION_CHOICES = [
        ('approved', 'Approved'),
        ('pending_review', 'Pending Review'),
        ('rejected', 'Rejected'),
    ]

    id = models.BigAutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    business = models.ForeignKey(
        'business.Business',
        on_delete=models.CASCADE,
        related_name='campaigns',
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=230, unique=True, blank=True)
    description = models.TextField()
    product_details = models.TextField(blank=True)
    target_audience = models.CharField(max_length=250, blank=True)
    target_location = models.CharField(max_length=150, default='Hyderabad')
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES, default='instagram')
    content_type = models.CharField(max_length=30, choices=CONTENT_TYPE_CHOICES, default='instagram_reel')
    budget = models.DecimalField(max_digits=12, decimal_places=2)
    creators_required = models.PositiveIntegerField(default=1)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    instructions = models.TextField(blank=True)
    deliverables = models.TextField(blank=True)
    disclosure_required = models.BooleanField(
        default=True,
        help_text='Require sponsored-content disclosure (#ad / Paid Partnership) per ASCI guidelines.',
    )

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    moderation_status = models.CharField(max_length=20, choices=MODERATION_CHOICES, default='approved')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'campaigns'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['business', 'status']),
            models.Index(fields=['status', 'moderation_status']),
            models.Index(fields=['target_location', 'platform']),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:180] or f'campaign-{uuid.uuid4().hex[:8]}'
            slug = base
            counter = 1
            while Campaign.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.business.name})"
