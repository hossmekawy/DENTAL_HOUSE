from django.urls import reverse_lazy, reverse
from django.shortcuts import redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse, HttpResponse
from django.db.models import Q, Sum, Count, Avg, F, Max, OuterRef, Subquery, DecimalField
from django.db import transaction
from decimal import Decimal
from django.contrib import messages
import json
from django.utils import timezone
from datetime import timedelta
from django.template.loader import render_to_string
from django.conf import settings

# PDF Generation
import pdfkit

# Local app imports
from .models import Customer, CustomerTransaction
from .forms import CustomerForm, CustomerPaymentForm

# Imports from other apps
from sales.models import Sale, SaleItem, SaleReturn, ReturnItem
from warehouse.models import Product, Inventory


class CustomerAccountListView(LoginRequiredMixin, ListView):
    model = Customer
    template_name = 'crm/customer_account_list.html'
    context_object_name = 'customers'
    paginate_by = 25

    def get_queryset(self):
        queryset = Customer.objects.annotate(
            calculated_balance=Sum('transactions__amount')
        ).order_by('name')
        return queryset


class CustomerStatementView(LoginRequiredMixin, DetailView):
    model = Customer
    template_name = 'crm/customer_statement.html'
    context_object_name = 'customer'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        customer = self.get_object()
        
        transactions = customer.transactions.select_related('sale').all().order_by('created_at')
        
        running_balance = 0
        transactions_with_details = []

        for trans in transactions:
            running_balance += trans.amount
            details = {
                'transaction': trans,
                'running_balance': running_balance
            }
            transactions_with_details.append(details)
            
        context['transactions_with_details'] = transactions_with_details
        
        if 'payment_form' not in context:
            context['payment_form'] = CustomerPaymentForm()
        
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = CustomerPaymentForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                customer = self.get_object()
                payment = form.save(commit=False)
                payment.customer = customer
                payment.transaction_type = 'PAYMENT'
                payment.created_by = self.request.user
                payment.save()
                new_balance = CustomerTransaction.objects.filter(customer=customer).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
                customer.balance = new_balance
                customer.save()
            messages.success(request, "تم تسجيل الدفعة بنجاح.")
            return redirect(reverse('crm:customer-statement', kwargs={'pk': self.object.pk}))
        else:
            context = self.get_context_data()
            context['payment_form'] = form
            messages.error(request, "الرجاء تصحيح الأخطاء في نموذج الدفعة.")
            return self.render_to_response(context)


class CustomerListView(LoginRequiredMixin, ListView):
    model = Customer
    template_name = 'crm/customer_list.html'
    context_object_name = 'customers'
    paginate_by = 15

    def get_queryset(self):
        """
        Overrides the default queryset to include annotations for search, filter,
        and displaying extra data in the list.
        """
        queryset = Customer.objects.all()

        # Subquery to find the name of the most purchased product for each customer
        most_purchased_subquery = SaleItem.objects.filter(
            sale__customer_id=OuterRef('pk'),
            sale__status__in=['COMPLETED', 'PENDING']
        ).values('product__name').annotate(
            total_qty=Sum('quantity')
        ).order_by('-total_qty').values('product__name')[:1]

        # Annotate the main queryset with calculated fields
        queryset = queryset.annotate(
            total_spent=Sum(
                F('sale__total_amount') - F('sale__discount'),
                filter=Q(sale__status__in=['COMPLETED', 'PENDING']),
                output_field=DecimalField()
            ),
            last_purchase_date=Max(
                'sale__sale_date',
                filter=Q(sale__status__in=['COMPLETED', 'PENDING'])
            ),
            most_purchased_product=Subquery(most_purchased_subquery)
        )

        # Handle Search
        search_query = self.request.GET.get('q', '')
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) | Q(phone__icontains=search_query)
            )

        # Handle Filters
        filter_by = self.request.GET.get('filter', '')
        if filter_by == 'has_debt':
            queryset = queryset.filter(balance__lt=0)
        elif filter_by == 'no_debt':
            queryset = queryset.filter(balance__gte=0)

        return queryset.order_by('-last_purchase_date')

    def get_context_data(self, **kwargs):
        """Pass search and filter values to the template."""
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('q', '')
        context['selected_filter'] = self.request.GET.get('filter', '')
        return context


class CustomerDetailView(LoginRequiredMixin, DetailView):
    model = Customer
    template_name = 'crm/customer_detail.html'
    context_object_name = 'customer'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        customer = self.get_object()
        
        # Get all completed or pending sales for this customer
        sales = Sale.objects.filter(customer=customer, status__in=['COMPLETED', 'PENDING'])
        
        # --- Calculations ---

        # 1. Total Invoices
        total_invoices = sales.count()
        context['total_invoices'] = total_invoices

        # 2. Financial Summary
        total_paid = customer.transactions.filter(transaction_type='PAYMENT').aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        debt = customer.balance  # This is the current balance/debt
        
        # --- FIX: Calculate sum of (total_amount - discount) at the database level ---
        total_purchase_value = sales.aggregate(
            total=Sum(F('total_amount') - F('discount'))
        )['total'] or Decimal('0.00')

        context['total_paid'] = total_paid
        context['debt'] = debt
        context['total_purchase_value'] = total_purchase_value

        # 3. Most Purchased Product
        most_purchased_item = SaleItem.objects.filter(sale__customer=customer)\
            .values('product__name', 'product__id')\
            .annotate(total_quantity=Sum('quantity'))\
            .order_by('-total_quantity').first()
        
        most_purchased_product = None
        if most_purchased_item:
            most_purchased_product = get_object_or_404(Product, id=most_purchased_item['product__id'])
        
        context['most_purchased_product_info'] = most_purchased_item
        context['most_purchased_product'] = most_purchased_product

        # 4. Returned Items Count
        total_returned_items = ReturnItem.objects.filter(sale_return__sale__customer=customer)\
            .aggregate(total=Sum('quantity'))['total'] or 0
        context['total_returned_items'] = total_returned_items

        # 5. Purchase Frequency & Average Invoice Value
        avg_invoice_value = Decimal('0.00')
        avg_weekly_purchases = 0
        avg_monthly_purchases = 0
        
        if total_invoices > 0:
            avg_invoice_value = total_purchase_value / total_invoices
            first_sale = sales.order_by('sale_date').first()
            if first_sale:
                days_as_customer = (timezone.now() - first_sale.sale_date).days
                if days_as_customer >= 1:
                    avg_weekly_purchases = total_invoices / (days_as_customer / 7)
                    avg_monthly_purchases = total_invoices / (days_as_customer / 30.44)

        context['avg_invoice_value'] = avg_invoice_value
        context['avg_weekly_purchases'] = avg_weekly_purchases
        context['avg_monthly_purchases'] = avg_monthly_purchases

        # 6. Debt-to-Purchase Ratio
        debt_ratio = 0
        if total_purchase_value > 0 and debt < 0:
            debt_ratio = (abs(debt) / total_purchase_value) * 100
        context['debt_ratio'] = debt_ratio

        # --- WhatsApp Integration Data ---
        whatsapp_phone = customer.phone
        if whatsapp_phone and whatsapp_phone.startswith('01'):
            whatsapp_phone = '2' + whatsapp_phone
        context['whatsapp_phone'] = whatsapp_phone

        # Message for debt reminder
        if debt < 0:
            context['debt_reminder_message'] = f"مرحباً {customer.name}، نود تذكيركم بلطف بأن لديكم رصيد مستحق بقيمة {abs(debt):.2f} جنيه. نتطلع لخدمتكم قريباً."
        
        # "We miss you" message logic
        last_sale = sales.order_by('-sale_date').first()
        show_miss_you_button = False
        # Check if last sale was more than 7 days ago
        if last_sale and (timezone.now() - last_sale.sale_date) > timedelta(days=7):
             show_miss_you_button = True
        # If no sales, check if customer was created more than 7 days ago
        elif not last_sale and (timezone.now() - customer.created_at) > timedelta(days=7):
             show_miss_you_button = True

        if show_miss_you_button:
            context['miss_you_message'] = f"مرحباً {customer.name}، لقد اشتقنا إليك! لم نرَك منذ فترة. نأمل أن تكون بخير ونتطلع لرؤيتك قريباً."
        context['show_miss_you_button'] = show_miss_you_button
        
        # Back-in-stock message for most purchased product
        show_back_in_stock_button = False
        if most_purchased_product:
            inventory_level = Inventory.objects.filter(product=most_purchased_product).aggregate(total_stock=Sum('quantity'))['total_stock'] or 0
            if inventory_level > 0:
                show_back_in_stock_button = True
                context['back_in_stock_message'] = f"مرحباً {customer.name}! منتجك المفضل '{most_purchased_product.name}' متوفر الآن. لا تفوّت الفرصة!"
        
        context['show_back_in_stock_button'] = show_back_in_stock_button

        return context


class CustomerCreateView(LoginRequiredMixin, CreateView):
    model = Customer
    form_class = CustomerForm
    template_name = 'crm/customer_form.html'
    success_url = reverse_lazy('crm:customer-list')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)

class CustomerUpdateView(LoginRequiredMixin, UpdateView):
    model = Customer
    form_class = CustomerForm
    template_name = 'crm/customer_form.html'
    
    def get_success_url(self):
        return reverse('crm:customer-detail', kwargs={'pk': self.object.pk})


class CustomerDeleteView(LoginRequiredMixin, DeleteView):
    model = Customer
    template_name = 'crm/customer_confirm_delete.html'
    success_url = reverse_lazy('crm:customer-list')


def search_customers(request):
    query = request.GET.get('query', '')
    if query:
        customers = Customer.objects.filter(
            Q(name__icontains=query) | Q(phone__icontains=query)
        )[:10]
        results = [{'id': c.id, 'text': f"{c.name} - {c.phone}"} for c in customers]
        return JsonResponse(results, safe=False)
    return JsonResponse([], safe=False)

def create_customer_ajax(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        form = CustomerForm(data)
        if form.is_valid():
            customer = form.save(commit=False)
            customer.created_by = request.user
            customer.save()
            return JsonResponse({'status': 'success', 'customer': {'id': customer.id, 'text': f"{customer.name} - {customer.phone}"}})
        else:
            return JsonResponse({'status': 'error', 'errors': form.errors}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)


class CustomerListPDFView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        # Get the same queryset as the list view, but without pagination
        list_view = CustomerListView()
        list_view.request = self.request
        customers = list_view.get_queryset()

        # Render the HTML template with the context
        html = render_to_string('pdf/crm/customer_list_pdf.html', {'customers': customers}, request=request)
        
        # Path to wkhtmltopdf executable
        path_wkhtmltopdf = settings.WKHTMLTOPDF_CMD
        config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)
        
        # PDF options
        options = {
            'page-size': 'A4',
            'margin-top': '0.75in',
            'margin-right': '0.75in',
            'margin-bottom': '0.75in',
            'margin-left': '0.75in',
            'encoding': "UTF-8",
            'no-outline': None,
            'enable-local-file-access': None # Important for loading local static files (like fonts)
        }

        # Generate PDF from the rendered HTML string
        pdf = pdfkit.from_string(html, False, configuration=config, options=options)

        # Create the HTTP response with the PDF
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = 'inline; filename="customer_list.pdf"'
        
        return response
