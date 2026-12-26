"""
apps/business/admin.py

Django Admin configuration for Business profiles and Products/Services.
"""

from django.contrib import admin
from .models import Business, BusinessService, BusinessBooking


class BusinessServiceInline(admin.TabularInline):
    model = BusinessService
    extra = 1
    fields = ('name', 'price', 'price_type', 'is_available', 'order')


@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'owner', 'category', 'city', 'phone',
        'is_active', 'is_verified', 'verification_status', 'is_featured', 'created_at',
    )
    list_filter = ('category', 'is_active', 'is_verified', 'verification_status', 'is_featured', 'created_at')
    search_fields = ('name', 'tagline', 'owner__email', 'phone', 'city', 'gst_number')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('uuid', 'created_at', 'updated_at')
    inlines = [BusinessServiceInline]
    actions = ['mark_verified', 'mark_rejected']

    fieldsets = (
        ('Basic Information', {
            'fields': ('owner', 'name', 'tagline', 'category', 'description', 'slug', 'uuid')
        }),
        ('Visual Branding', {
            'fields': ('logo', 'cover_image')
        }),
        ('Direct Contact', {
            'fields': ('phone', 'whatsapp', 'email', 'website')
        }),
        ('Social Links', {
            'classes': ('collapse',),
            'fields': ('instagram', 'facebook', 'twitter', 'linkedin', 'youtube')
        }),
        ('Location & Maps', {
            'fields': ('address', 'city', 'state', 'pincode', 'maps_url', 'target_cities')
        }),
        ('Operating Hours & Settings', {
            'fields': ('working_hours', 'is_active', 'is_verified', 'allow_public_indexing')
        }),
        ('Advertiser Verification & Billing', {
            'fields': ('verification_status', 'verification_notes', 'gst_number', 'is_featured', 'featured_until')
        }),
        ('Timestamps', {
            'classes': ('collapse',),
            'fields': ('created_at', 'updated_at')
        }),
    )

    def mark_verified(self, request, queryset):
        queryset.update(verification_status='verified', is_verified=True)
        self.message_user(request, f"{queryset.count()} business(es) marked as verified.")
    mark_verified.short_description = 'Verify selected businesses'

    def mark_rejected(self, request, queryset):
        queryset.update(verification_status='rejected', is_verified=False)
        self.message_user(request, f"{queryset.count()} business(es) marked as rejected.")
    mark_rejected.short_description = 'Reject verification for selected businesses'


@admin.register(BusinessService)
class BusinessServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'business', 'price', 'price_type', 'is_available', 'order', 'created_at')
    list_filter = ('price_type', 'is_available', 'created_at')
    search_fields = ('name', 'description', 'business__name')


@admin.register(BusinessBooking)
class BusinessBookingAdmin(admin.ModelAdmin):
    list_display = ('booking_code', 'business', 'customer_name', 'customer_phone', 'date', 'time_slot', 'guests_count', 'status', 'created_at')
    list_filter = ('status', 'date', 'created_at', 'business')
    search_fields = ('booking_code', 'customer_name', 'customer_phone', 'business__name', 'special_requests')
    readonly_fields = ('booking_code', 'created_at', 'updated_at')

