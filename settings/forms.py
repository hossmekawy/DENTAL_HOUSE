from django import forms
from .models import CompanySetting

class CompanySettingForm(forms.ModelForm):
    class Meta:
        model = CompanySetting
        fields = '__all__'
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'invoice_title': forms.TextInput(attrs={'class': 'form-control'}),
            'invoice_subtitle': forms.TextInput(attrs={'class': 'form-control'}),
            'invoice_thank_you_note': forms.TextInput(attrs={'class': 'form-control'}),
            'invoice_footer_note': forms.TextInput(attrs={'class': 'form-control'}),
            'website_url': forms.TextInput(attrs={'class': 'form-control'}),
        }
