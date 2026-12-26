from django import forms
from apps.business.models import Business
from .models import Campaign


class CampaignForm(forms.ModelForm):
    class Meta:
        model = Campaign
        fields = [
            'business', 'title', 'description', 'product_details',
            'target_audience', 'target_location', 'platform', 'content_type',
            'budget', 'creators_required', 'start_date', 'end_date',
            'instructions', 'deliverables', 'disclosure_required', 'status',
        ]
        widgets = {
            'business': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'product_details': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'target_audience': forms.TextInput(attrs={'class': 'form-control'}),
            'target_location': forms.TextInput(attrs={'class': 'form-control'}),
            'platform': forms.Select(attrs={'class': 'form-select'}),
            'content_type': forms.Select(attrs={'class': 'form-select'}),
            'budget': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '1'}),
            'creators_required': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'instructions': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'deliverables': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'disclosure_required': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['business'].queryset = Business.objects.filter(owner=user)
