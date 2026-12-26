from django.contrib import admin
from .models import SavedCreator


@admin.register(SavedCreator)
class SavedCreatorAdmin(admin.ModelAdmin):
    list_display = ('user', 'creator', 'notes', 'created_at')
    search_fields = ('user__email', 'creator__display_name', 'notes')
    readonly_fields = ('created_at',)
