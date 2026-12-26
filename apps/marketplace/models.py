"""
apps/marketplace/models.py

Marketplace discovery models:
 - SavedCreator (shortlist bookmarking for businesses/users)
"""

from django.conf import settings
from django.db import models


class SavedCreator(models.Model):
    """Shortlisted creator bookmarked by a business owner or authenticated user."""

    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='saved_creators',
    )
    creator = models.ForeignKey(
        'creators.CreatorProfile',
        on_delete=models.CASCADE,
        related_name='saved_by',
    )
    notes = models.CharField(max_length=250, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'marketplace_saved_creators'
        verbose_name = 'Saved Creator'
        verbose_name_plural = 'Saved Creators'
        unique_together = ('user', 'creator')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.email} saved {self.creator.display_name}"
