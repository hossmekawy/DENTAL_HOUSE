from django.contrib import admin
from .models import Sale, SaleItem, Payment, SaleReturn, ReturnItem

class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0
    readonly_fields = ('product', 'quantity', 'unit_price', 'total_price')

class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'sale_date', 'grand_total', 'amount_paid', 'balance_due', 'status', 'created_by')
    list_filter = ('status', 'sale_date')
    search_fields = ('id', 'customer__name', 'customer__phone')
    inlines = [SaleItemInline, PaymentInline]

class ReturnItemInline(admin.TabularInline):
    model = ReturnItem
    extra = 0

@admin.register(SaleReturn)
class SaleReturnAdmin(admin.ModelAdmin):
    list_display = ('id', 'sale', 'return_date', 'total_refunded_amount', 'processed_by')
    list_filter = ('return_date',)
    search_fields = ('sale__id', 'sale__customer__name')
    inlines = [ReturnItemInline]

admin.site.register(Payment)
