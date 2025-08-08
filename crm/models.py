from django.db import models
from django.conf import settings
from django.utils import timezone

class Customer(models.Model):
    name = models.CharField(max_length=255, verbose_name="الاسم")
    phone = models.CharField(max_length=20, unique=True, verbose_name="رقم الهاتف")
    email = models.EmailField(blank=True, null=True, verbose_name="البريد الإلكتروني")
    address = models.TextField(blank=True, null=True, verbose_name="العنوان")
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="الرصيد الحالي")
    notes = models.TextField(blank=True, null=True, verbose_name="ملاحظات")
    # --- FIX: Use default=timezone.now for better migration support ---
    created_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return self.name

class CustomerTransaction(models.Model):
    TRANSACTION_TYPE_CHOICES = [
        ('SALE', 'فاتورة بيع'),
        ('PAYMENT', 'دفعة سداد'),
        ('RETURN', 'مرتجع'),
        ('ADJUSTMENT', 'تسوية رصيد'),
    ]
    customer = models.ForeignKey(Customer, related_name='transactions', on_delete=models.CASCADE, verbose_name="العميل")
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE_CHOICES, verbose_name="نوع الحركة")
    amount = models.DecimalField(max_digits=10, decimal_places=2, help_text="المبلغ يكون بالسالب في حالة الشراء والموجب في حالة السداد", verbose_name="المبلغ")
    sale = models.ForeignKey('sales.Sale', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="الفاتورة المرتبطة")
    sale_return = models.ForeignKey('sales.SaleReturn', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="المرتجع المرتبط")
    notes = models.TextField(blank=True, null=True, verbose_name="ملاحظات")
    # --- FIX: Use default=timezone.now for better migration support ---
    created_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return f"{self.get_transaction_type_display()} for {self.customer.name} - Amount: {self.amount}"

    class Meta:
        ordering = ['-created_at']
