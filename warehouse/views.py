from django.utils import timezone # Use timezone-aware now
from datetime import timedelta

from django.db import transaction
from django.http import JsonResponse, HttpResponseRedirect
from django.shortcuts import render, get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, FormView, TemplateView

from sales.models import SaleItem
from .models import Warehouse, Category, Product, Inventory, WarehouseTransfer, StockMovement
from .forms import WarehouseForm, CategoryForm, ProductForm, SingleTransferForm, StockMovementForm, InventoryTransactionForm, StockMovementFilterForm
from django.contrib import messages
import json
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum, Q, F, OuterRef, Subquery, IntegerField
from django.db.models.functions import TruncDay, Coalesce




# Warehouse Views
class WarehouseListView(ListView):
    model = Warehouse
    template_name = 'warehouse/warehouse_list.html'

class WarehouseDetailView(DetailView):
    model = Warehouse
    template_name = 'warehouse/warehouse_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        warehouse = self.get_object()

        # Get all products in this warehouse
        inventory_items = Inventory.objects.filter(warehouse=warehouse, quantity__gt=0).select_related('product').order_by('-quantity')
        context['inventory_items'] = inventory_items

        # Get all stock movements for this warehouse
        stock_movements = StockMovement.objects.filter(warehouse=warehouse).select_related('product', 'user').order_by('-date')
        context['stock_movements'] = stock_movements

        # --- Chart 1: Top 5 Products by Quantity ---
        top_products = inventory_items[:5]
        context['product_chart_labels'] = json.dumps([p.product.name for p in top_products])
        context['product_chart_data'] = json.dumps([p.quantity for p in top_products])

        # --- Chart 2: Stock Movements (Total Quantity IN vs OUT) ---
        movements_in = StockMovement.objects.filter(warehouse=warehouse, movement_type='IN').aggregate(total=Sum('quantity'))['total'] or 0
        
        # For OUT, quantities are stored as negative, so we sum them and take the absolute value.
        movements_out_raw = StockMovement.objects.filter(warehouse=warehouse, movement_type='OUT').aggregate(total=Sum('quantity'))['total'] or 0
        movements_out = abs(movements_out_raw or 0)
        
        context['movement_chart_labels'] = json.dumps(['الكمية الداخلة', 'الكمية الخارجة'])
        # Convert Decimal to float for JSON serialization
        context['movement_chart_data'] = json.dumps([float(movements_in), float(movements_out)])

        return context

class WarehouseCreateView(CreateView):
    model = Warehouse
    form_class = WarehouseForm
    template_name = 'warehouse/warehouse_form.html'
    success_url = reverse_lazy('warehouse:warehouse-list')

class WarehouseUpdateView(UpdateView):
    model = Warehouse
    form_class = WarehouseForm
    template_name = 'warehouse/warehouse_form.html'
    success_url = reverse_lazy('warehouse:warehouse-list')

class WarehouseDeleteView(DeleteView):
    model = Warehouse
    template_name = 'warehouse/warehouse_confirm_delete.html'
    success_url = reverse_lazy('warehouse:warehouse-list')


# Category Views
class CategoryListView(ListView):
    model = Category
    template_name = 'warehouse/category_list.html'

class CategoryCreateView(CreateView):
    model = Category
    form_class = CategoryForm
    template_name = 'warehouse/category_form.html'
    success_url = reverse_lazy('warehouse:category-list')

class CategoryUpdateView(UpdateView):
    model = Category
    form_class = CategoryForm
    template_name = 'warehouse/category_form.html'
    success_url = reverse_lazy('warehouse:category-list')

class CategoryDeleteView(DeleteView):
    model = Category
    template_name = 'warehouse/category_confirm_delete.html'
    success_url = reverse_lazy('warehouse:category-list')


# Product Views
class ProductListView(LoginRequiredMixin, ListView):
    model = Product
    template_name = 'warehouse/product_list.html'
    context_object_name = 'products'
    paginate_by = 15

    def get_queryset(self):
        # --- FIX: Use Subqueries to prevent duplicated counts ---
        # Subquery to get total stock for each product
        inventory_total = Inventory.objects.filter(
            product=OuterRef('pk')
        ).values('product').annotate(
            total=Sum('quantity')
        ).values('total')

        # Subquery to get total sold quantity for each product
        sales_total = SaleItem.objects.filter(
            product=OuterRef('pk')
        ).values('product').annotate(
            total=Sum('quantity')
        ).values('total')

        # Annotate the main queryset with the results of the subqueries
        queryset = Product.objects.annotate(
            total_quantity=Coalesce(Subquery(inventory_total), 0, output_field=IntegerField()),
            total_sold_quantity=Coalesce(Subquery(sales_total), 0, output_field=IntegerField())
        ).order_by('name')
        # --- END OF FIX ---

        search_query = self.request.GET.get('q', '')
        category_id = self.request.GET.get('category', '')

        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) | Q(sku__icontains=search_query)
            )

        if category_id:
            queryset = queryset.filter(category_id=category_id)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['search_query'] = self.request.GET.get('q', '')
        context['selected_category'] = self.request.GET.get('category', '')
        return context


class ProductDetailView(LoginRequiredMixin, DetailView):
    model = Product
    template_name = 'warehouse/product_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = self.get_object()

        total_quantity = Inventory.objects.filter(product=product).aggregate(total=Sum('quantity'))['total']
        self.object.total_quantity = total_quantity or 0
        context['inventory_list'] = Inventory.objects.filter(product=product, quantity__gt=0)
        
        sale_items = SaleItem.objects.filter(product=product).select_related('sale', 'sale__customer').order_by('-sale__sale_date')
        context['sale_transactions'] = sale_items

        total_sold = sale_items.aggregate(total=Sum('quantity'))['total'] or 0
        context['total_sold_quantity'] = total_sold

        total_revenue = sale_items.aggregate(total=Sum(F('quantity') * F('unit_price')))['total'] or 0
        context['total_revenue'] = total_revenue

        total_cost = total_sold * (product.cost_price or 0)
        total_profit = total_revenue - total_cost
        context['total_profit'] = total_profit

        # --- NEW PERIODIC SALES DATA ---
        now = timezone.now()
        context['sales_last_24_hours'] = sale_items.filter(sale__sale_date__gte=now - timedelta(days=1)).aggregate(total=Sum('quantity'))['total'] or 0
        context['sales_last_7_days'] = sale_items.filter(sale__sale_date__gte=now - timedelta(days=7)).aggregate(total=Sum('quantity'))['total'] or 0
        context['sales_last_30_days'] = sale_items.filter(sale__sale_date__gte=now - timedelta(days=30)).aggregate(total=Sum('quantity'))['total'] or 0
        context['sales_last_365_days'] = sale_items.filter(sale__sale_date__gte=now - timedelta(days=365)).aggregate(total=Sum('quantity'))['total'] or 0

        # Profit Chart Data
        context['profit_chart_labels'] = json.dumps(['إجمالي الإيرادات', 'إجمالي التكلفة', 'صافي الربح'])
        context['profit_chart_data'] = json.dumps([float(total_revenue), float(total_cost), float(total_profit)])

        # Sales Over Time Chart Data
        today = timezone.now().date()
        thirty_days_ago = today - timedelta(days=29)
        date_range = [thirty_days_ago + timedelta(days=x) for x in range(30)]
        sales_map = {date.strftime('%Y-%m-%d'): 0 for date in date_range}

        sales_over_time_qs = (
            sale_items.filter(sale__sale_date__date__gte=thirty_days_ago)
            .annotate(day=TruncDay('sale__sale_date'))
            .values('day')
            .annotate(daily_total=Sum('quantity'))
            .order_by('day')
        )
        for sale_data in sales_over_time_qs:
            day_str = sale_data['day'].strftime('%Y-%m-%d')
            if day_str in sales_map:
                sales_map[day_str] = sale_data['daily_total']
        
        context['sales_chart_labels'] = json.dumps(list(sales_map.keys()))
        context['sales_chart_data'] = json.dumps(list(sales_map.values()))

        return context

class ProductCreateView(CreateView):
    model = Product
    form_class = ProductForm
    template_name = 'warehouse/product_form.html'
    success_url = reverse_lazy('warehouse:product-list')

class ProductUpdateView(UpdateView):
    model = Product
    form_class = ProductForm
    template_name = 'warehouse/product_form.html'
    success_url = reverse_lazy('warehouse:product-list')

class ProductDeleteView(DeleteView):
    model = Product
    template_name = 'warehouse/product_confirm_delete.html'
    success_url = reverse_lazy('warehouse:product-list')


class SingleTransferView(LoginRequiredMixin, FormView):
    form_class = SingleTransferForm
    template_name = 'warehouse/transfer_single_form.html'
    success_url = reverse_lazy('warehouse:transfer-list')

    def form_valid(self, form):
        product = form.cleaned_data['product']
        from_warehouse = form.cleaned_data['from_warehouse']
        to_warehouse = form.cleaned_data['to_warehouse']
        quantity = form.cleaned_data['quantity']

        try:
            with transaction.atomic():
                # 1. Check stock in source warehouse
                source_inventory = Inventory.objects.get(product=product, warehouse=from_warehouse)
                if source_inventory.quantity < quantity:
                    messages.error(self.request, f"لا توجد كمية كافية من المنتج '{product.name}' في المستودع '{from_warehouse.name}'.")
                    return self.form_invalid(form)

                # 2. Update source inventory
                source_inventory.quantity -= quantity
                source_inventory.save()

                # 3. Update destination inventory
                dest_inventory, created = Inventory.objects.get_or_create(
                    product=product,
                    warehouse=to_warehouse,
                    defaults={'quantity': 0}
                )
                dest_inventory.quantity += quantity
                dest_inventory.save()

                # 4. Log the transfer
                WarehouseTransfer.objects.create(
                    product=product,
                    from_warehouse=from_warehouse,
                    to_warehouse=to_warehouse,
                    quantity=quantity,
                    user=self.request.user
                )
                
                # 5. Log stock movements
                StockMovement.objects.create(
                    product=product, warehouse=from_warehouse, quantity=-quantity, 
                    movement_type='TRANSFER', notes=f"تحويل إلى {to_warehouse.name}", user=self.request.user
                )
                StockMovement.objects.create(
                    product=product, warehouse=to_warehouse, quantity=quantity, 
                    movement_type='TRANSFER', notes=f"تحويل من {from_warehouse.name}", user=self.request.user
                )

            messages.success(self.request, "تم التحويل بنجاح.")
        except Inventory.DoesNotExist:
            messages.error(self.request, f"المنتج '{product.name}' غير موجود في المستودع المصدر.")
            return self.form_invalid(form)
        except Exception as e:
            messages.error(self.request, f"حدث خطأ: {e}")
            return self.form_invalid(form)
            
        return super().form_valid(form)

class TransferListView(LoginRequiredMixin, ListView):
    model = WarehouseTransfer
    template_name = 'warehouse/transfer_list.html'
    context_object_name = 'transfers'
    ordering = ['-transfer_date']

class StockMovementListView(LoginRequiredMixin, ListView):
    model = StockMovement
    template_name = 'warehouse/stock_movement_list.html'
    context_object_name = 'movements'
    paginate_by = 25

    def get_queryset(self):
        queryset = StockMovement.objects.select_related('product', 'warehouse', 'user').order_by('-date')
        self.filter_form = StockMovementFilterForm(self.request.GET)

        if self.filter_form.is_valid():
            q = self.filter_form.cleaned_data.get('q')
            product = self.filter_form.cleaned_data.get('product')
            warehouse = self.filter_form.cleaned_data.get('warehouse')
            movement_type = self.filter_form.cleaned_data.get('movement_type')
            start_date = self.filter_form.cleaned_data.get('start_date')
            end_date = self.filter_form.cleaned_data.get('end_date')
            user = self.filter_form.cleaned_data.get('user')

            if q:
                queryset = queryset.filter(
                    Q(product__name__icontains=q) |
                    Q(product__sku__icontains=q) |
                    Q(notes__icontains=q)
                )
            if product:
                queryset = queryset.filter(product=product)
            if warehouse:
                queryset = queryset.filter(warehouse=warehouse)
            if movement_type:
                queryset = queryset.filter(movement_type=movement_type)
            if start_date:
                queryset = queryset.filter(date__date__gte=start_date)
            if end_date:
                queryset = queryset.filter(date__date__lte=end_date)
            if user:
                queryset = queryset.filter(user=user)
        
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = self.filter_form
        query_params = self.request.GET.copy()
        if 'page' in query_params:
            del query_params['page']
        context['query_params'] = query_params.urlencode()
        return context

class SingleStockMovementView(LoginRequiredMixin, CreateView):
    model = StockMovement
    form_class = StockMovementForm
    template_name = 'warehouse/stock_movement_form.html'
    success_url = reverse_lazy('warehouse:movement-list')

    def form_valid(self, form):
        try:
            with transaction.atomic():
                movement = form.save(commit=False)
                movement.user = self.request.user
                
                inventory, created = Inventory.objects.get_or_create(
                    product=movement.product,
                    warehouse=movement.warehouse,
                    defaults={'quantity': 0}
                )
                
                # Adjust quantity based on movement type
                adjusted_quantity = movement.quantity
                if movement.movement_type == 'OUT':
                    if inventory.quantity < adjusted_quantity:
                        messages.error(self.request, f"الكمية غير كافية للمنتج '{movement.product.name}'.")
                        return self.form_invalid(form)
                    adjusted_quantity = -adjusted_quantity

                inventory.quantity += adjusted_quantity
                inventory.save()
                movement.save()
                
            messages.success(self.request, "تم تسجيل حركة المخزون بنجاح.")
        except Exception as e:
            messages.error(self.request, f"حدث خطأ: {e}")
            return self.form_invalid(form)

        return super().form_valid(form)

class InventoryTransactionView(LoginRequiredMixin, CreateView):
    model = StockMovement
    form_class = InventoryTransactionForm
    template_name = 'warehouse/inventory_transaction.html'
    success_url = reverse_lazy('warehouse:movement-list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = "تسجيل حركة مخزون جديدة"
        return context

    def form_valid(self, form):
        try:
            with transaction.atomic():
                movement = form.save(commit=False)
                movement.user = self.request.user
                
                inventory, created = Inventory.objects.get_or_create(
                    product=movement.product,
                    warehouse=movement.warehouse,
                    defaults={'quantity': 0}
                )
                
                form_quantity = movement.quantity 

                if movement.movement_type == 'OUT':
                    if inventory.quantity < form_quantity:
                        messages.error(self.request, f"الكمية غير كافية للمنتج '{movement.product.name}'.")
                        return self.form_invalid(form)
                    
                    inventory.quantity -= form_quantity
                    movement.quantity = -form_quantity
                
                elif movement.movement_type == 'IN':
                    inventory.quantity += form_quantity
                
                inventory.save()
                movement.save()
                
            messages.success(self.request, "تم تسجيل حركة المخزون بنجاح.")
        except Exception as e:
            messages.error(self.request, f"حدث خطأ: {e}")
            return self.form_invalid(form)

        return HttpResponseRedirect(self.get_success_url())



# --- Views for Bulk Operations (AJAX) ---

class BulkTransferView(LoginRequiredMixin, TemplateView):
    template_name = 'warehouse/transfer_bulk_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['warehouses'] = Warehouse.objects.all()
        return context

class BulkStockMovementView(LoginRequiredMixin, TemplateView):
    template_name = 'warehouse/stock_movement_bulk_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['warehouses'] = Warehouse.objects.all()
        context['products'] = Product.objects.all()
        return context


def get_inventory_for_warehouse(request):
    """
    AJAX view to fetch all products in a given warehouse.
    THIS VIEW IS NOW CORRECTED.
    """
    warehouse_id = request.GET.get('warehouse_id')
    if not warehouse_id:
        return JsonResponse({'error': 'Warehouse ID is required'}, status=400)
    
    # We filter for items that have a quantity greater than 0
    inventory_items = Inventory.objects.filter(warehouse_id=warehouse_id, quantity__gt=0).select_related('product')
    
    products_data = []
    for item in inventory_items:
        # --- FIX ---
        # We now correctly add the selling_price and image_url to the response.
        image_url = item.product.image.url if item.product.image else None
        
        products_data.append({
            'id': item.product.id,
            'name': item.product.name,
            'sku': item.product.sku,
            'quantity': item.quantity,
            'selling_price': item.product.selling_price, # Added this line
            'image_url': image_url                     # Added this line
        })

    return JsonResponse({'products': products_data})

@transaction.atomic
def process_bulk_transfer(request):
    """
    AJAX view to process multiple transfers at once.
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    
    try:
        data = json.loads(request.body)
        from_warehouse_id = data.get('from_warehouse_id')
        to_warehouse_id = data.get('to_warehouse_id')
        transfers = data.get('transfers', [])

        if not all([from_warehouse_id, to_warehouse_id, transfers]):
            return JsonResponse({'error': 'Missing data'}, status=400)

        from_warehouse = get_object_or_404(Warehouse, id=from_warehouse_id)
        to_warehouse = get_object_or_404(Warehouse, id=to_warehouse_id)

        for item in transfers:
            product_id = item.get('product_id')
            quantity = int(item.get('quantity'))

            if quantity <= 0:
                continue

            product = get_object_or_404(Product, id=product_id)
            
            # Logic is similar to single transfer
            source_inventory = Inventory.objects.get(product=product, warehouse=from_warehouse)
            if source_inventory.quantity < quantity:
                raise Exception(f"كمية غير كافية للمنتج {product.name}")

            source_inventory.quantity -= quantity
            source_inventory.save()

            dest_inventory, _ = Inventory.objects.get_or_create(product=product, warehouse=to_warehouse, defaults={'quantity': 0})
            dest_inventory.quantity += quantity
            dest_inventory.save()

            WarehouseTransfer.objects.create(
                product=product, from_warehouse=from_warehouse, to_warehouse=to_warehouse,
                quantity=quantity, user=request.user
            )
            StockMovement.objects.create(
                product=product, warehouse=from_warehouse, quantity=-quantity,
                movement_type='TRANSFER', notes=f"تحويل إلى {to_warehouse.name}", user=request.user
            )
            StockMovement.objects.create(
                product=product, warehouse=to_warehouse, quantity=quantity,
                movement_type='TRANSFER', notes=f"تحويل من {from_warehouse.name}", user=request.user
            )

        return JsonResponse({'success': 'تمت التحويلات بنجاح.'})

    except Inventory.DoesNotExist as e:
        return JsonResponse({'error': str(e)}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'حدث خطأ: {e}'}, status=500)

@transaction.atomic
def process_bulk_movement(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)

    try:
        data = json.loads(request.body)
        movements = data.get('movements', [])

        if not movements:
            return JsonResponse({'error': 'No movements provided'}, status=400)

        for item in movements:
            product = get_object_or_404(Product, id=item.get('product_id'))
            warehouse = get_object_or_404(Warehouse, id=item.get('warehouse_id'))
            quantity = int(item.get('quantity'))
            movement_type = item.get('movement_type')
            notes = item.get('notes', '')

            if quantity == 0:
                continue

            # Create the stock movement record
            StockMovement.objects.create(
                product=product,
                warehouse=warehouse,
                quantity=quantity,
                movement_type=movement_type,
                notes=notes,
                user=request.user
            )

            # Update the main inventory
            inventory, _ = Inventory.objects.get_or_create(
                product=product,
                warehouse=warehouse,
                defaults={'quantity': 0}
            )
            
            # For bulk, we assume 'IN' means adding and 'OUT' means subtracting
            if movement_type == 'IN':
                inventory.quantity += quantity
            elif movement_type == 'OUT':
                if inventory.quantity < quantity:
                    raise Exception(f"لا توجد كمية كافية للمنتج {product.name} في المستودع {warehouse.name}")
                inventory.quantity -= quantity
            
            inventory.save()

        return JsonResponse({'success': 'تم تسجيل الحركات بنجاح.'})

    except Exception as e:
        return JsonResponse({'error': f'حدث خطأ: {e}'}, status=500)


class ProductProfitabilityView(LoginRequiredMixin, DetailView):
    model = Product
    template_name = 'warehouse/product_profitability.html'
    context_object_name = 'product'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = self.get_object()

        # Get all sale items and cost histories, ordered by date
        sale_items = SaleItem.objects.filter(product=product).select_related('sale', 'sale__customer').order_by('sale__sale_date')
        cost_histories = list(product.cost_history.all().order_by('date'))

        # Function to find the cost at a specific date
        def get_cost_at_date(sale_date):
            applicable_cost = None
            for history in cost_histories:
                if history.date <= sale_date:
                    applicable_cost = history.cost_price
                else:
                    break # Since histories are sorted, we can stop
            return applicable_cost or product.cost_price

        # Process sales to calculate profit
        sales_with_profit = []
        cumulative_profit = 0
        profit_over_time_data = []

        for item in sale_items:
            cost_at_sale = get_cost_at_date(item.sale.sale_date)
            profit = (item.unit_price - cost_at_sale) * item.quantity
            item.cost_at_sale = cost_at_sale
            item.profit = profit
            sales_with_profit.append(item)
            
            cumulative_profit += profit
            profit_over_time_data.append({
                'date': item.sale.sale_date.strftime('%Y-%m-%d'),
                'profit': float(cumulative_profit)
            })

        context['sales_with_profit'] = sales_with_profit
        
        # Prepare data for the profit over time chart
        context['chart_labels'] = json.dumps([d['date'] for d in profit_over_time_data])
        context['profit_data'] = json.dumps([d['profit'] for d in profit_over_time_data])
        
        # Get cost history for the table
        context['cost_history_list'] = cost_histories

        return context