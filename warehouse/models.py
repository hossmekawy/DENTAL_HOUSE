from django.db import models
from django.conf import settings
from PIL import Image
from io import BytesIO
from django.core.files.base import ContentFile

class Warehouse(models.Model):
    name = models.CharField(max_length=255, verbose_name="اسم المستودع")
    address = models.TextField(verbose_name="العنوان")
    contact_person = models.CharField(max_length=100, blank=True, null=True, verbose_name="مسؤول التواصل")
    phone_number = models.CharField(max_length=20, blank=True, null=True, verbose_name="رقم الهاتف")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "مستودع"
        verbose_name_plural = "المستودعات"


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="اسم الفئة")
    description = models.TextField(blank=True, null=True, verbose_name="الوصف")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "فئة"
        verbose_name_plural = "الفئات"


class Product(models.Model):
    name = models.CharField(max_length=255, verbose_name="اسم المنتج")
    description = models.TextField(blank=True, null=True, verbose_name="الوصف")
    category = models.ForeignKey(Category, related_name='products', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="الفئة")
    sku = models.CharField(max_length=100, unique=True, verbose_name="SKU")
    # --- UPDATED: Added ImageField ---
    image = models.ImageField(upload_to='product_images/', blank=True, null=True, verbose_name="صورة المنتج")
    cost_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="سعر التكلفة")
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="سعر البيع")

    def __str__(self):
        return self.name

    # --- NEW: Auto-resize image on save ---
    def save(self, *args, **kwargs):
        if self.image:
            img = Image.open(self.image)
            
            # Set a max size for the image to keep POS fast
            max_size = (300, 300)
            img.thumbnail(max_size)
            
            # Save the resized image back to the same field
            thumb_io = BytesIO()
            img.save(thumb_io, format=img.format, quality=85)
            
            # Create a new Django file-like object to save
            self.image.save(self.image.name, ContentFile(thumb_io.getvalue()), save=False)

        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "منتج"
        verbose_name_plural = "المنتجات"


class Inventory(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="المنتج")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, verbose_name="المستودع")
    quantity = models.PositiveIntegerField(default=0, verbose_name="الكمية")
    last_updated = models.DateTimeField(auto_now=True, verbose_name="آخر تحديث")

    def __str__(self):
        return f"{self.quantity} of {self.product.name} at {self.warehouse.name}"

    class Meta:
        unique_together = ('product', 'warehouse')
        verbose_name = "مخزون"
        verbose_name_plural = "المخزون"


class WarehouseTransfer(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="المنتج")
    from_warehouse = models.ForeignKey(Warehouse, related_name='transfers_from', on_delete=models.CASCADE, verbose_name="من مستودع")
    to_warehouse = models.ForeignKey(Warehouse, related_name='transfers_to', on_delete=models.CASCADE, verbose_name="إلى مستودع")
    quantity = models.PositiveIntegerField(verbose_name="الكمية")
    transfer_date = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ التحويل")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="المستخدم")

    def __str__(self):
        return f"Transfer of {self.quantity} {self.product.name} from {self.from_warehouse} to {self.to_warehouse}"

    class Meta:
        verbose_name = "تحويل مخزني"
        verbose_name_plural = "التحويلات المخزنية"


class StockMovement(models.Model):
    MOVEMENT_TYPES = [
        ('IN', 'إضافة (شراء/إدخال أولي)'),
        ('OUT', 'إخراج (بيع/تلف)'),
        ('TRANSFER', 'تحويل'),
    ]
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="المنتج")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, verbose_name="المستودع")
    quantity = models.IntegerField(verbose_name="الكمية")
    movement_type = models.CharField(max_length=10, choices=MOVEMENT_TYPES, verbose_name="نوع الحركة")
    date = models.DateTimeField(auto_now_add=True, verbose_name="التاريخ")
    notes = models.TextField(blank=True, null=True, verbose_name="ملاحظات")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="المستخدم")

    def __str__(self):
        return f"{self.movement_type}: {self.quantity} of {self.product.name} at {self.warehouse.name}"

    class Meta:
        verbose_name = "حركة مخزون"
        verbose_name_plural = "حركات المخزون"

# --- NEW MODEL: ProductCostHistory ---
class ProductCostHistory(models.Model):
    """Stores a record of a product's cost price at a specific point in time."""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='cost_history', verbose_name="المنتج")
    cost_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="سعر التكلفة")
    date = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ التغيير")

    class Meta:
        ordering = ['-date']
        verbose_name = "سجل تكلفة المنتج"
        verbose_name_plural = "سجلات تكلفة المنتج"

    def __str__(self):
        return f"{self.product.name} - {self.cost_price} on {self.date.date()}"

