from django.contrib import admin
from .models import CreatorCategory, CreatorProfile, CreatorRateCard, CreatorPortfolioItem


@admin.register(CreatorCategory)
class CreatorCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon', 'is_active', 'order')
    list_editable = ('is_active', 'order')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


class RateCardInline(admin.TabularInline):
    model = CreatorRateCard
    extra = 0


class PortfolioInline(admin.TabularInline):
    model = CreatorPortfolioItem
    extra = 0


@admin.register(CreatorProfile)
class CreatorProfileAdmin(admin.ModelAdmin):
    list_display = (
        'display_name', 'user', 'city', 'availability_status',
        'verification_status', 'is_featured', 'is_active', 'created_at',
    )
    list_filter = ('verification_status', 'availability_status', 'is_featured', 'is_active', 'city')
    search_fields = ('display_name', 'user__email', 'city', 'tagline')
    readonly_fields = ('uuid', 'rating_avg', 'review_count', 'completed_campaigns_count', 'created_at', 'updated_at')
    inlines = [RateCardInline, PortfolioInline]
    actions = ['mark_verified', 'mark_rejected']

    def mark_verified(self, request, queryset):
        queryset.update(verification_status='verified')
        self.message_user(request, f"{queryset.count()} creator(s) marked as verified.")
    mark_verified.short_description = 'Mark selected creators as Verified'

    def mark_rejected(self, request, queryset):
        queryset.update(verification_status='rejected')
        self.message_user(request, f"{queryset.count()} creator(s) marked as rejected.")
    mark_rejected.short_description = 'Mark selected creators as Rejected'


@admin.register(CreatorRateCard)
class CreatorRateCardAdmin(admin.ModelAdmin):
    list_display = ('creator', 'service_type', 'title', 'price', 'turnaround_days', 'is_active')
    list_filter = ('service_type', 'is_active')
    search_fields = ('creator__display_name', 'title')


@admin.register(CreatorPortfolioItem)
class CreatorPortfolioItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'creator', 'brand_name', 'platform', 'is_highlighted', 'is_manual_metric', 'published_date')
    list_filter = ('platform', 'is_highlighted', 'is_manual_metric')
    search_fields = ('title', 'brand_name', 'creator__display_name')
