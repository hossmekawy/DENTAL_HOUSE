from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, F, ExpressionWrapper, DecimalField
from django.db.models.functions import Coalesce, TruncDay
from django.utils import timezone
from datetime import timedelta
import json
from decimal import Decimal # <-- Import Decimal here

# Import models from all relevant apps
from sales.models import Sale
from crm.models import Customer
from supplier.models import Supplier
from warehouse.models import Product, Inventory

@login_required
def dashboard(request):
    """
    Renders the main dashboard page with a comprehensive set of business metrics.
    """
    # --- Sales Metrics ---
    sales = Sale.objects.filter(status__in=['COMPLETED', 'PENDING'])
    today = timezone.now().date()
    start_of_today = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.min.time()))
    
    sales_today = sales.filter(sale_date__gte=start_of_today)
    
    total_revenue = sales.aggregate(total=Coalesce(Sum(F('total_amount') - F('discount')), Decimal('0.0')))['total']
    revenue_today = sales_today.aggregate(total=Coalesce(Sum(F('total_amount') - F('discount')), Decimal('0.0')))['total']
    
    total_sales_count = sales.count()
    sales_count_today = sales_today.count()

    # --- CRM Metrics ---
    total_customers = Customer.objects.count()
    customer_debt = Customer.objects.filter(balance__lt=0).aggregate(total=Coalesce(Sum('balance'), Decimal('0.0')))['total']

    # --- Supplier & Purchasing Metrics ---
    total_suppliers = Supplier.objects.count()
    supplier_debt = Supplier.objects.filter(balance__gt=0).aggregate(total=Coalesce(Sum('balance'), Decimal('0.0')))['total']

    # --- Warehouse & Inventory Metrics ---
    total_products = Product.objects.count()
    low_stock_products = Product.objects.annotate(
        stock_level=Coalesce(Sum('inventory__quantity'), 0)
    ).filter(stock_level__gt=0, stock_level__lte=10).order_by('stock_level')

    # --- Chart Data: Sales over the last 7 days ---
    seven_days_ago = today - timedelta(days=6)
    date_range = [seven_days_ago + timedelta(days=x) for x in range(7)]
    sales_map = {date.strftime('%Y-%m-%d'): 0 for date in date_range}

    # FIX: Use TruncDay to ensure 'day' is a date object
    sales_over_time_qs = (
        sales.filter(sale_date__date__gte=seven_days_ago)
        .annotate(day=TruncDay('sale_date'))
        .values('day')
        .annotate(daily_total=Sum(F('total_amount') - F('discount')))
        .order_by('day')
    )
    
    for sale_data in sales_over_time_qs:
        # Now sale_data['day'] is a date object and can be formatted
        day_str = sale_data['day'].strftime('%Y-%m-%d')
        if day_str in sales_map:
            sales_map[day_str] = float(sale_data['daily_total'])

    # --- Chart Data: Top 5 Selling Products ---
    top_selling_products = Product.objects.annotate(
        total_sold=Coalesce(Sum('saleitem__quantity'), 0)
    ).filter(total_sold__gt=0).order_by('-total_sold')[:5]

    context = {
        'total_revenue': total_revenue,
        'revenue_today': revenue_today,
        'total_sales_count': total_sales_count,
        'sales_count_today': sales_count_today,
        'total_customers': total_customers,
        'total_suppliers': total_suppliers,
        'customer_debt': abs(customer_debt),
        'supplier_debt': supplier_debt,
        'total_products': total_products,
        'low_stock_products': low_stock_products,
        'recent_sales': sales.order_by('-sale_date')[:5],
        'sales_chart_labels': json.dumps(list(sales_map.keys())),
        'sales_chart_data': json.dumps(list(sales_map.values())),
        'top_products_chart_labels': json.dumps([p.name for p in top_selling_products]),
        'top_products_chart_data': json.dumps([p.total_sold for p in top_selling_products]),
    }
    return render(request, 'dashboard.html', context)
