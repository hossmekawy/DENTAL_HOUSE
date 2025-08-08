from django import forms
from .models import Warehouse, Category, Product, WarehouseTransfer, StockMovement
# NEW: Import the User model
from django.contrib.auth import get_user_model

class WarehouseForm(forms.ModelForm):
    class Meta:
        model = Warehouse
        fields = ['name', 'address', 'contact_person', 'phone_number']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'contact_person': forms.TextInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
        }

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'description', 'category', 'sku', 'cost_price', 'selling_price', 'image']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'sku': forms.TextInput(attrs={'class': 'form-control'}),
            'cost_price': forms.NumberInput(attrs={'class': 'form-control'}),
            'selling_price': forms.NumberInput(attrs={'class': 'form-control'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }


class SingleTransferForm(forms.Form):
    product = forms.ModelChoiceField(queryset=Product.objects.all(), label="المنتج", widget=forms.Select(attrs={'class': 'form-select'}))
    from_warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.all(), label="من مستودع", widget=forms.Select(attrs={'class': 'form-select'}))
    to_warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.all(), label="إلى مستودع", widget=forms.Select(attrs={'class': 'form-select'}))
    quantity = forms.IntegerField(min_value=1, label="الكمية", widget=forms.NumberInput(attrs={'class': 'form-control'}))

    def clean(self):
        cleaned_data = super().clean()
        from_warehouse = cleaned_data.get("from_warehouse")
        to_warehouse = cleaned_data.get("to_warehouse")

        if from_warehouse == to_warehouse:
            raise forms.ValidationError("لا يمكن التحويل إلى نفس المستودع.")
        
        return cleaned_data

class StockMovementForm(forms.ModelForm):
    class Meta:
        model = StockMovement
        fields = ['product', 'warehouse', 'quantity', 'movement_type', 'notes']
        widgets = {
            'product': forms.Select(attrs={'class': 'form-select'}),
            'warehouse': forms.Select(attrs={'class': 'form-select'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control'}),
            'movement_type': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

class InventoryTransactionForm(forms.ModelForm):
    MOVEMENT_CHOICES = [
        ('IN', 'إضافة (شراء/إدخال أولي)'),
        ('OUT', 'إخراج (بيع/تلف)'),
    ]
    movement_type = forms.ChoiceField(
        choices=MOVEMENT_CHOICES, 
        label="نوع الحركة", 
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = StockMovement
        fields = ['product', 'warehouse', 'quantity', 'movement_type', 'notes']
        widgets = {
            'product': forms.Select(attrs={'class': 'form-select'}),
            'warehouse': forms.Select(attrs={'class': 'form-select'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['quantity'].min_value = 1
        self.fields['quantity'].help_text = "أدخل كمية موجبة. سيتم تعديل المخزون بناءً على نوع الحركة."

# NEW: Form for filtering stock movements
class StockMovementFilterForm(forms.Form):
    q = forms.CharField(
        label="بحث (اسم المنتج, SKU, ملاحظات)",
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'بحث...'})
    )
    product = forms.ModelChoiceField(
        label="المنتج",
        queryset=Product.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    warehouse = forms.ModelChoiceField(
        label="المستودع",
        queryset=Warehouse.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    movement_type = forms.ChoiceField(
        label="نوع الحركة",
        choices=[('', 'الكل')] + StockMovement.MOVEMENT_TYPES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    start_date = forms.DateField(
        label="من تاريخ",
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    end_date = forms.DateField(
        label="إلى تاريخ",
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    user = forms.ModelChoiceField(
        label="المستخدم",
        queryset=get_user_model().objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
