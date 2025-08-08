from django import forms
from decimal import Decimal
from .models import Customer, CustomerTransaction

class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['name', 'phone', 'email', 'address', 'notes']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

class CustomerPaymentForm(forms.ModelForm):
    """
    Form for recording a new payment from a customer.
    """
    amount = forms.DecimalField(
        label="المبلغ المدفوع",
        min_value=Decimal('0.01'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'required': True})
    )

    class Meta:
        model = CustomerTransaction
        fields = ['amount', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'اكتب ملاحظات هنا (مثال: دفعة تحت الحساب)...'}),
        }
