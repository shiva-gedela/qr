from django.contrib import admin
from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('collaboration', 'reviewer', 'reviewer_role', 'rating', 'is_visible', 'created_at')
    list_filter = ('rating', 'reviewer_role', 'is_visible')
