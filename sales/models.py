from django.db import models
from django.conf import settings
from crm.models import Customer
from warehouse.models import Product

class Sale(models.Model):
    STATUS_CHOICES = [
        ('COMPLETED', 'مكتملة'),
        ('PENDING', 'قيد الدفع'),
        ('CANCELLED', 'ملغاة'),
        ('RETURNED', 'مرتجع جزئي/كلي'),
    ]
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, verbose_name="العميل")
    sale_date = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ البيع")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.0, verbose_name="المبلغ الإجمالي")
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0.0, verbose_name="المبلغ المدفوع")
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0.0, verbose_name="الخصم")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING', verbose_name="الحالة")
    notes = models.TextField(blank=True, null=True, verbose_name="ملاحظات")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    @property
    def grand_total(self):
        return self.total_amount - self.discount

    @property
    def balance_due(self):
        return self.grand_total - self.amount_paid

    def __str__(self):
        return f"Sale #{self.pk} - {self.customer.name}"

class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name="المنتج")
    quantity = models.PositiveIntegerField(verbose_name="الكمية")
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="سعر الوحدة")

    @property
    def total_price(self):
        return self.quantity * self.unit_price

    def __str__(self):
        return f"{self.quantity} of {self.product.name}"

class Payment(models.Model):
    METHOD_CHOICES = [
        ('CASH', 'نقدي'),
        ('INSTAPAY', 'انستا باي'),
        ('VODAFONE_CASH', 'فودافون كاش'),
        ('BANK_TRANSFER', 'تحويل بنكي'),
        ('CREDIT_CARD', 'بطاقة ائتمان'),
    ]
    sale = models.ForeignKey(Sale, related_name='payments', on_delete=models.CASCADE)
    payment_date = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الدفع")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="المبلغ")
    payment_method = models.CharField(max_length=20, choices=METHOD_CHOICES, verbose_name="طريقة الدفع")
    reference_code = models.CharField(max_length=100, blank=True, null=True, verbose_name="الرقم المرجعي")
    phone_number = models.CharField(max_length=20, blank=True, null=True, verbose_name="رقم الهاتف (للمحافظ الإلكترونية)")
    # --- THIS IS THE FIX ---
    instapay_account = models.CharField(max_length=100, blank=True, null=True, verbose_name="حساب انستا باي")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return f"Payment of {self.amount} for Sale #{self.sale.pk}"


class SaleReturn(models.Model):
    """Represents a return transaction against an original sale."""
    sale = models.ForeignKey(Sale, on_delete=models.PROTECT, verbose_name="الفاتورة الأصلية")
    return_date = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الإرجاع")
    reason = models.TextField(blank=True, null=True, verbose_name="سبب الإرجاع")
    total_refunded_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.0, verbose_name="المبلغ المسترد")
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, verbose_name="تمت المعالجة بواسطة")

    def __str__(self):
        return f"Return for Sale #{self.sale.pk} on {self.return_date.date()}"

class ReturnItem(models.Model):
    """Represents a single item being returned in a SaleReturn transaction."""
    sale_return = models.ForeignKey(SaleReturn, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name="المنتج المرتجع")
    quantity = models.PositiveIntegerField(verbose_name="الكمية المرتجعة")
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="سعر الوحدة عند البيع")

    @property
    def total_price(self):
        return self.quantity * self.unit_price

    def __str__(self):
        return f"{self.quantity} of {self.product.name} returned"
