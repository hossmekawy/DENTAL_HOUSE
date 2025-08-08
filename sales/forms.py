from django import forms
from .models import Payment, Sale

class SaleStatusForm(forms.ModelForm):
    class Meta:
        model = Sale
        fields = ['status']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
        }
        labels = {
            'status': 'الحالة الجديدة للفاتورة'
        }

class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['amount', 'payment_method', 'reference_code', 'phone_number', 'instapay_account']
        widgets = {
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'id': 'payment-amount'}),
            'payment_method': forms.Select(attrs={'class': 'form-select', 'id': 'payment-method'}),
            'reference_code': forms.TextInput(attrs={'class': 'form-control', 'id': 'reference-code'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'id': 'phone-number'}),
            'instapay_account': forms.TextInput(attrs={'class': 'form-control', 'id': 'instapay-account'}),
        }

class FindSaleForm(forms.Form):
    sale_id = forms.IntegerField(
        label="أدخل رقم الفاتورة",
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 1021'})
    )

class CreateReturnForm(forms.Form):
    reason = forms.CharField(
        label="سبب الإرجاع (اختياري)",
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
    )

    def __init__(self, *args, **kwargs):
        sale_items = kwargs.pop('sale_items', None)
        super().__init__(*args, **kwargs)

        if sale_items:
            for item in sale_items:
                self.fields[f'return_item_{item.pk}'] = forms.BooleanField(
                    label=f"إرجاع: {item.product.name}",
                    required=False
                )
                self.fields[f'quantity_{item.pk}'] = forms.IntegerField(
                    label="الكمية المرتجعة",
                    min_value=1,
                    max_value=item.quantity,
                    required=False,
                    widget=forms.NumberInput(attrs={'class': 'form-control', 'style': 'max-width: 100px;'})
                )
