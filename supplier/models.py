from django.db import models
from django.conf import settings
from django.db.models import Sum
from django.utils import timezone
from warehouse.models import Product, Warehouse

class Supplier(models.Model):
    name = models.CharField(max_length=255, verbose_name="اسم المورد")
    contact_person = models.CharField(max_length=100, blank=True, null=True, verbose_name="مسؤول التواصل")
    email = models.EmailField(blank=True, null=True, verbose_name="البريد الإلكتروني")
    phone = models.CharField(max_length=20, blank=True, null=True, verbose_name="رقم الهاتف")
    address = models.TextField(blank=True, null=True, verbose_name="العنوان")
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="الرصيد الحالي")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "مورد"
        verbose_name_plural = "الموردون"

class PurchaseOrder(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'قيد الانتظار'),
        ('COMPLETED', 'مكتمل'),
        ('CANCELLED', 'ملغي'),
    ]
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchase_orders", verbose_name="المورد")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, verbose_name="المستودع المستلم")
    order_date = models.DateField(auto_now_add=True, verbose_name="تاريخ الطلب")
    expected_date = models.DateField(blank=True, null=True, verbose_name="التاريخ المتوقع للاستلام")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING', verbose_name="الحالة")
    notes = models.TextField(blank=True, null=True, verbose_name="ملاحظات")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="purchase_orders")

    @property
    def total_cost(self):
        return self.items.aggregate(total=Sum('total_cost'))['total'] or 0.00

    def __str__(self):
        return f"Purchase Order #{self.pk} from {self.supplier.name}"

    class Meta:
        verbose_name = "طلب شراء"
        verbose_name_plural = "طلبات الشراء"
        ordering = ['-order_date']

class PurchaseOrderItem(models.Model):
    purchase_order = models.ForeignKey(PurchaseOrder, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name="المنتج")
    quantity = models.PositiveIntegerField(verbose_name="الكمية")
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="تكلفة الوحدة")

    @property
    def total_cost(self):
        return self.quantity * self.unit_cost

    def __str__(self):
        return f"{self.quantity} of {self.product.name}"

    class Meta:
        verbose_name = "بند طلب الشراء"
        verbose_name_plural = "بنود طلبات الشراء"

class SupplierTransaction(models.Model):
    TRANSACTION_TYPE_CHOICES = [
        ('PURCHASE', 'فاتورة شراء'),
        ('PAYMENT', 'دفعة سداد'),
        ('ADJUSTMENT', 'تسوية رصيد'),
    ]
    supplier = models.ForeignKey(Supplier, related_name='transactions', on_delete=models.CASCADE, verbose_name="المورد")
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE_CHOICES, verbose_name="نوع الحركة")
    amount = models.DecimalField(max_digits=10, decimal_places=2, help_text="المبلغ يكون بالموجب في حالة الشراء والسالب في حالة السداد", verbose_name="المبلغ")
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="طلب الشراء المرتبط")
    notes = models.TextField(blank=True, null=True, verbose_name="ملاحظات")
    created_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return f"{self.get_transaction_type_display()} for {self.supplier.name} - Amount: {self.amount}"

    class Meta:
        verbose_name = "حركة حساب مورد"
        verbose_name_plural = "حركات حسابات الموردين"
        ordering = ['-created_at']
