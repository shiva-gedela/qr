from django import forms
from apps.social_accounts.models import SocialAccount
from .models import CreatorProfile, CreatorCategory, CreatorRateCard, CreatorPortfolioItem


class CreatorProfileForm(forms.ModelForm):
    languages_text = forms.CharField(
        required=False,
        label='Languages (comma-separated)',
        help_text='Example: English, Telugu, Hindi',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'English, Telugu, Hindi'}),
    )
    audience_locations_text = forms.CharField(
        required=False,
        label='Top Audience Cities (comma-separated)',
        help_text='Example: Hyderabad, Warangal, Bengaluru',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Hyderabad, Secunderabad, Vizag'}),
    )

    class Meta:
        model = CreatorProfile
        fields = [
            'display_name', 'tagline', 'bio', 'profile_image',
            'categories', 'city', 'state', 'availability_status',
            'allow_public_indexing',
        ]
        widgets = {
            'display_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Priya Rao Tech'}),
            'tagline': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Short headline shown on marketplace cards'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'profile_image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'categories': forms.CheckboxSelectMultiple(),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Hyderabad'}),
            'state': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Telangana'}),
            'availability_status': forms.Select(attrs={'class': 'form-select'}),
            'allow_public_indexing': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['categories'].queryset = CreatorCategory.objects.filter(is_active=True)
        if self.instance and self.instance.pk:
            self.fields['languages_text'].initial = ', '.join(self.instance.languages or [])
            self.fields['audience_locations_text'].initial = ', '.join(self.instance.audience_locations or [])

    def save(self, commit=True):
        obj = super().save(commit=False)
        langs = self.cleaned_data.get('languages_text', '')
        locs = self.cleaned_data.get('audience_locations_text', '')
        obj.languages = [x.strip() for x in langs.split(',') if x.strip()][:10]
        obj.audience_locations = [x.strip() for x in locs.split(',') if x.strip()][:15]
        if commit:
            obj.save()
            self.save_m2m()
        return obj


class SocialAccountForm(forms.ModelForm):
    class Meta:
        model = SocialAccount
        fields = ['platform', 'handle', 'profile_url', 'followers_count', 'engagement_rate', 'avg_views']
        widgets = {
            'platform': forms.Select(attrs={'class': 'form-select'}),
            'handle': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '@yourhandle'}),
            'profile_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://instagram.com/yourhandle'}),
            'followers_count': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Optional (leave blank if unknown)'}),
            'engagement_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': 'Optional % e.g. 4.2'}),
            'avg_views': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Optional'}),
        }


class CreatorRateCardForm(forms.ModelForm):
    class Meta:
        model = CreatorRateCard
        fields = ['service_type', 'title', 'description', 'price', 'turnaround_days', 'revisions_included', 'is_active']
        widgets = {
            'service_type': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional custom name'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '1'}),
            'turnaround_days': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'revisions_included': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class CreatorPortfolioItemForm(forms.ModelForm):
    class Meta:
        model = CreatorPortfolioItem
        fields = [
            'title', 'brand_name', 'platform', 'content_url',
            'thumbnail', 'description', 'result_summary', 'is_highlighted', 'published_date',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'brand_name': forms.TextInput(attrs={'class': 'form-control'}),
            'platform': forms.Select(attrs={'class': 'form-select'}),
            'content_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://...'}),
            'thumbnail': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'result_summary': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Self-reported 42K views'}),
            'is_highlighted': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'published_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }
