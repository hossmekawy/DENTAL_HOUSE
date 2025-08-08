from decimal import Decimal
from django.db import transaction
from django.http import JsonResponse, HttpResponse
from django.views import View
from django.views.generic import TemplateView, FormView, ListView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404 , render, redirect
from django.urls import reverse_lazy, reverse
from django.db.models import Sum, Count, F, ExpressionWrapper, DecimalField, Q
from django.db.models.functions import Coalesce, TruncDay
from django.utils import timezone
from datetime import timedelta
import json
from django.conf import settings
from django.template.loader import render_to_string
from django.contrib import messages

# PDF Generation
import pdfkit

from crm.models import Customer , CustomerTransaction
from sales.forms import FindSaleForm, CreateReturnForm, SaleStatusForm
from warehouse.models import Product, Inventory, StockMovement, Warehouse
from .models import Sale, SaleItem, Payment, SaleReturn, ReturnItem


class SaleListView(LoginRequiredMixin, ListView):
    model = Sale
    template_name = 'sales/sale_list.html'
    context_object_name = 'sales'
    paginate_by = 20

    def get_queryset(self):
        queryset = Sale.objects.select_related('customer').all()

        # Handle Search
        search_query = self.request.GET.get('q', '')
        if search_query:
            queryset = queryset.filter(
                Q(id__icontains=search_query) |
                Q(customer__name__icontains=search_query) |
                Q(customer__phone__icontains=search_query)
            )

        # Handle Status Filter
        status_filter = self.request.GET.get('status', '')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        return queryset.order_by('-sale_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('q', '')
        context['selected_status'] = self.request.GET.get('status', '')
        # Pass status choices for the filter dropdown
        context['status_choices'] = Sale.STATUS_CHOICES
        return context


class UpdateSaleStatusView(LoginRequiredMixin, UpdateView):
    model = Sale
    form_class = SaleStatusForm
    template_name = 'sales/update_sale_status.html'
    success_url = reverse_lazy('sales:sale-list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['sale'] = self.get_object()
        return context

    def form_valid(self, form):
        messages.success(self.request, f"تم تحديث حالة الفاتورة #{self.object.pk} بنجاح.")
        return super().form_valid(form)


class POSView(LoginRequiredMixin, TemplateView):
    template_name = 'sales/pos.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['warehouses'] = Warehouse.objects.all()
        return context

class ProcessSaleView(LoginRequiredMixin, View):
    
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        try:
            data = json.loads(request.body)
            
            customer_id = data.get('customer_id')
            cart_items = data.get('cart')
            payment_data = data.get('payment')
            warehouse_id = data.get('warehouse_id')
            discount = Decimal(data.get('discount', '0.00'))

            if not all([customer_id, cart_items, payment_data, warehouse_id]):
                return JsonResponse({'status': 'error', 'message': 'بيانات الطلب غير مكتملة.'}, status=400)

            customer = get_object_or_404(Customer, pk=customer_id)
            warehouse = get_object_or_404(Warehouse, pk=warehouse_id)

            sale = Sale.objects.create(
                customer=customer,
                discount=discount,
                created_by=request.user
            )

            total_sale_amount = Decimal('0.0')
            for item_data in cart_items:
                product = Product.objects.get(id=item_data['id'])
                quantity = int(item_data['quantity'])
                
                inventory_item = Inventory.objects.get(product=product, warehouse=warehouse)
                if inventory_item.quantity < quantity:
                    raise Exception(f"الكمية غير كافية للمنتج: {product.name}")

                inventory_item.quantity -= quantity
                inventory_item.save()

                sale_item = SaleItem.objects.create(
                    sale=sale,
                    product=product,
                    quantity=quantity,
                    unit_price=product.selling_price
                )
                total_sale_amount += sale_item.total_price

                StockMovement.objects.create(
                    product=product,
                    warehouse=warehouse,
                    quantity=-quantity,
                    movement_type='OUT',
                    notes=f"بيع للعميل {customer.name} (فاتورة #{sale.pk})",
                    user=request.user
                )

            sale.total_amount = total_sale_amount
            
            payment_amount = Decimal(payment_data.get('amount', '0.00'))
            
            Payment.objects.create(
                sale=sale,
                amount=payment_amount,
                payment_method=payment_data.get('method'),
                reference_code=payment_data.get('reference'),
                phone_number=payment_data.get('phone'),
                instapay_account=payment_data.get('instapay'),
                user=request.user
            )
            
            sale.amount_paid = payment_amount
            if sale.balance_due <= 0:
                sale.status = 'COMPLETED'
            else:
                sale.status = 'PENDING'
            sale.save()

            CustomerTransaction.objects.create(
                customer=customer,
                transaction_type='SALE',
                amount=-sale.grand_total,
                sale=sale,
                notes=f"فاتورة بيع رقم #{sale.pk}",
                created_by=request.user
            )
            
            if payment_amount > 0:
                CustomerTransaction.objects.create(
                    customer=customer,
                    transaction_type='PAYMENT',
                    amount=payment_amount,
                    sale=sale,
                    notes=f"دفعة سداد لفاتورة #{sale.pk}",
                    created_by=request.user
                )

            customer.balance = CustomerTransaction.objects.filter(customer=customer).aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
            customer.save()

            invoice_data_for_sharing = {
                'sale_id': sale.pk,
                'customer_name': sale.customer.name,
                'customer_phone': sale.customer.phone,
                'items': [
                    {'name': item.product.name, 'quantity': item.quantity, 'total': item.total_price}
                    for item in sale.items.all()
                ],
                'subtotal': sale.total_amount,
                'discount': sale.discount,
                'grand_total': sale.grand_total,
                'paid': sale.amount_paid,
                'due': sale.balance_due
            }

            return JsonResponse({
                'status': 'success', 
                'message': 'تمت عملية البيع بنجاح!', 
                'sale_id': sale.pk,
                'invoice_data': invoice_data_for_sharing
            })

        except Inventory.DoesNotExist:
            transaction.set_rollback(True)
            return JsonResponse({'status': 'error', 'message': 'أحد المنتجات غير موجود في مخزون هذا المستودع.'}, status=400)
        except Exception as e:
            transaction.set_rollback(True)
            return JsonResponse({'status': 'error', 'message': f'حدث خطأ: {str(e)}'}, status=500)


class InvoiceView(LoginRequiredMixin, View):
    def get(self, request, sale_id, *args, **kwargs):
        sale = get_object_or_404(Sale, pk=sale_id)
        output_format = request.GET.get('output', 'html') 
        template_type = request.GET.get('template', 'a4')

        context = {'sale': sale}
        
        template_name = f'sales/invoices/{template_type}_invoice.html'
        
        if output_format == 'pdf':
            html_string = render_to_string(template_name, context, request=request)
            
            path_wkhtmltopdf = settings.WKHTMLTOPDF_CMD
            config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)
            
            options = {
                'page-size': 'A4' if template_type == 'a4' else 'A5',
                'margin-top': '0.5in',
                'margin-right': '0.5in',
                'margin-bottom': '0.5in',
                'margin-left': '0.5in',
                'encoding': "UTF-8",
                'no-outline': None,
                'enable-local-file-access': None
            }
            
            pdf = pdfkit.from_string(html_string, False, configuration=config, options=options)
            
            response = HttpResponse(pdf, content_type='application/pdf')
            response['Content-Disposition'] = f'inline; filename="invoice_{sale.pk}.pdf"'
            return response

        html_string = render_to_string(template_name, context)
        return HttpResponse(html_string)


class FindSaleForReturnView(LoginRequiredMixin, FormView):
    template_name = 'sales/returns/find_return.html'
    form_class = FindSaleForm
    
    def form_valid(self, form):
        sale_id = form.cleaned_data['sale_id']
        if Sale.objects.filter(pk=sale_id).exists():
            return redirect('sales:create-return', sale_id=sale_id)
        else:
            messages.error(self.request, f"لم يتم العثور على فاتورة بالرقم {sale_id}")
            return redirect('sales:find-sale-for-return')

class CreateReturnView(LoginRequiredMixin, View):
    def get(self, request, sale_id):
        sale = get_object_or_404(Sale, pk=sale_id)
        form = CreateReturnForm(sale_items=sale.items.all())

        # Augment sale items with their corresponding form fields
        # This makes rendering in the template much easier
        sale_items_with_forms = []
        for item in sale.items.all():
            sale_items_with_forms.append({
                'item': item,
                'return_field': form[f'return_item_{item.pk}'],
                'quantity_field': form[f'quantity_{item.pk}']
            })

        context = {
            'form': form,
            'sale': sale,
            'sale_items_with_forms': sale_items_with_forms
        }
        return render(request, 'sales/returns/create_return.html', context)

    @transaction.atomic
    def post(self, request, sale_id):
        sale = get_object_or_404(Sale, pk=sale_id)
        form = CreateReturnForm(request.POST, sale_items=sale.items.all())

        if form.is_valid():
            # ... (rest of the post logic remains the same)
            items_to_return = []
            total_refund = Decimal('0.0')

            for sale_item in sale.items.all():
                if form.cleaned_data.get(f'return_item_{sale_item.pk}'):
                    return_qty = form.cleaned_data.get(f'quantity_{sale_item.pk}')
                    if not return_qty or return_qty <= 0:
                        messages.error(request, f"الرجاء إدخال كمية صحيحة للمنتج: {sale_item.product.name}")
                        
                        # Re-populate context for re-rendering the form
                        sale_items_with_forms = []
                        for item in sale.items.all():
                            sale_items_with_forms.append({
                                'item': item,
                                'return_field': form[f'return_item_{item.pk}'],
                                'quantity_field': form[f'quantity_{item.pk}']
                            })
                        context = {
                            'form': form, 
                            'sale': sale,
                            'sale_items_with_forms': sale_items_with_forms
                        }
                        return render(request, 'sales/returns/create_return.html', context)
                    
                    items_to_return.append({
                        'product': sale_item.product,
                        'quantity': return_qty,
                        'unit_price': sale_item.unit_price
                    })
                    total_refund += return_qty * sale_item.unit_price

            if not items_to_return:
                messages.error(request, "الرجاء تحديد منتج واحد على الأقل للإرجاع.")
                # Re-populate context for re-rendering the form
                sale_items_with_forms = []
                for item in sale.items.all():
                    sale_items_with_forms.append({
                        'item': item,
                        'return_field': form[f'return_item_{item.pk}'],
                        'quantity_field': form[f'quantity_{item.pk}']
                    })
                context = {
                    'form': form, 
                    'sale': sale,
                    'sale_items_with_forms': sale_items_with_forms
                }
                return render(request, 'sales/returns/create_return.html', context)

            sale_return = SaleReturn.objects.create(
                sale=sale,
                reason=form.cleaned_data['reason'],
                total_refunded_amount=total_refund,
                processed_by=request.user
            )

            for item_data in items_to_return:
                ReturnItem.objects.create(
                    sale_return=sale_return,
                    product=item_data['product'],
                    quantity=item_data['quantity'],
                    unit_price=item_data['unit_price']
                )
                inventory_item = Inventory.objects.filter(product=item_data['product']).first()
                if inventory_item:
                    inventory_item.quantity += item_data['quantity']
                    inventory_item.save()
                    StockMovement.objects.create(
                        product=item_data['product'],
                        warehouse=inventory_item.warehouse,
                        quantity=item_data['quantity'],
                        movement_type='IN',
                        notes=f"إرجاع من فاتورة #{sale.pk}",
                        user=request.user
                    )
            
            CustomerTransaction.objects.create(
                customer=sale.customer,
                transaction_type='RETURN',
                amount=total_refund,
                sale_return=sale_return,
                notes=f"مرتجع من فاتورة #{sale.pk}",
                created_by=request.user
            )
            sale.customer.balance = CustomerTransaction.objects.filter(customer=sale.customer).aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
            sale.customer.save()

            sale.status = 'RETURNED'
            sale.save()

            messages.success(request, f"تم تسجيل المرتجع بنجاح للفاتورة رقم {sale.pk}.")
            return redirect('sales:find-sale-for-return')

        # If form is not valid, re-render with the augmented context
        sale_items_with_forms = []
        for item in sale.items.all():
            sale_items_with_forms.append({
                'item': item,
                'return_field': form[f'return_item_{item.pk}'],
                'quantity_field': form[f'quantity_{item.pk}']
            })
        context = {
            'form': form, 
            'sale': sale,
            'sale_items_with_forms': sale_items_with_forms
        }
        return render(request, 'sales/returns/create_return.html', context)

class SalesReportView(LoginRequiredMixin, TemplateView):
    template_name = 'sales/reports/sales_report.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = "تقارير المبيعات"

        sales = Sale.objects.filter(status__in=['COMPLETED', 'PENDING'])
        
        total_revenue_agg = sales.aggregate(
            total=Sum(F('total_amount') - F('discount'))
        )
        total_revenue = total_revenue_agg['total'] or Decimal('0.00')

        total_sales_count = sales.count()
        
        profit_expression = ExpressionWrapper(F('items__quantity') * (F('items__unit_price') - F('items__product__cost_price')), output_field=DecimalField())
        total_profit = Sale.objects.filter(status__in=['COMPLETED', 'PENDING']).annotate(profit=profit_expression).aggregate(total_profit=Sum('profit'))['total_profit'] or Decimal('0.00')
        
        context['total_revenue'] = total_revenue
        context['total_sales_count'] = total_sales_count
        context['total_profit'] = total_profit
        context['avg_sale_value'] = total_revenue / total_sales_count if total_sales_count > 0 else 0

        total_outstanding_balance = Customer.objects.filter(balance__lt=0).aggregate(total=Sum('balance'))['total'] or Decimal('0.00')
        context['total_outstanding_balance'] = abs(total_outstanding_balance)
        
        all_products_profit = Product.objects.annotate(
            profit_per_unit=ExpressionWrapper(F('selling_price') - F('cost_price'), output_field=DecimalField())
        ).order_by('-profit_per_unit')
        context['all_products_profit'] = all_products_profit
        
        top_selling_products = Product.objects.annotate(
            total_sold=Coalesce(Sum('saleitem__quantity'), 0)
        ).filter(total_sold__gt=0).order_by('-total_sold')[:5]
        
        products_with_sales = SaleItem.objects.values_list('product_id', flat=True).distinct()
        unsold_products = Product.objects.exclude(id__in=products_with_sales)

        low_stock_products = Product.objects.annotate(
            stock_level=Coalesce(Sum('inventory__quantity'), 0)
        ).filter(stock_level__gt=0, stock_level__lte=10).order_by('stock_level')

        context['top_selling_products'] = top_selling_products
        context['unsold_products'] = unsold_products
        context['low_stock_products'] = low_stock_products

        today = timezone.now().date()
        thirty_days_ago = today - timedelta(days=29)
        date_range = [thirty_days_ago + timedelta(days=x) for x in range(30)]
        sales_map = {date.strftime('%Y-%m-%d'): 0 for date in date_range}

        sales_over_time_qs = (
            Sale.objects.filter(sale_date__date__gte=thirty_days_ago)
            .annotate(day=TruncDay('sale_date'))
            .values('day')
            .annotate(daily_total=Sum(F('total_amount') - F('discount')))
            .order_by('day')
        )
        
        for sale_data in sales_over_time_qs:
            day_str = sale_data['day'].strftime('%Y-%m-%d')
            if day_str in sales_map:
                sales_map[day_str] = float(sale_data['daily_total'])

        context['sales_chart_labels'] = json.dumps(list(sales_map.keys()))
        context['sales_chart_data'] = json.dumps(list(sales_map.values()))
        
        context['top_products_chart_labels'] = json.dumps([p.name for p in top_selling_products])
        context['top_products_chart_data'] = json.dumps([p.total_sold for p in top_selling_products])

        return context
