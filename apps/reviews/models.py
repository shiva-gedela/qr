from decimal import Decimal
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg


class Review(models.Model):
    """Genuine post-campaign review between a Business and a Creator."""

    ROLE_CHOICES = [
        ('business', 'Business reviewing Creator'),
        ('creator', 'Creator reviewing Business'),
    ]

    id = models.BigAutoField(primary_key=True)
    collaboration = models.ForeignKey(
        'collaborations.CollaborationRequest',
        on_delete=models.CASCADE,
        related_name='reviews',
    )
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='given_reviews')
    reviewee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='received_reviews')
    reviewer_role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    is_visible = models.BooleanField(default=True, help_text='Controlled by admin moderation')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'marketplace_reviews'
        unique_together = ('collaboration', 'reviewer')
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.reviewer_role == 'business':
            creator = self.collaboration.creator
            agg = Review.objects.filter(
                collaboration__creator=creator,
                reviewer_role='business',
                is_visible=True,
            ).aggregate(avg=Avg('rating'))
            creator.rating_avg = Decimal(str(round(agg['avg'] or 0, 2)))
            creator.review_count = Review.objects.filter(
                collaboration__creator=creator,
                reviewer_role='business',
                is_visible=True,
            ).count()
            creator.save(update_fields=['rating_avg', 'review_count'])
