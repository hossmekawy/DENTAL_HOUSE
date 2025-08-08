from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy, reverse
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse
from django.db.models import Sum
from decimal import Decimal

from .models import Supplier, PurchaseOrder, PurchaseOrderItem, SupplierTransaction
from warehouse.models import Product, Inventory, ProductCostHistory, StockMovement
from .forms import SupplierForm, PurchaseOrderForm, PurchaseOrderItemFormSet, SupplierPaymentForm

# --- Supplier CRUD ---
class SupplierListView(LoginRequiredMixin, ListView):
    model = Supplier
    template_name = 'supplier/supplier_list.html'

class SupplierDetailView(LoginRequiredMixin, DetailView):
    model = Supplier
    template_name = 'supplier/supplier_detail.html'

class SupplierCreateView(LoginRequiredMixin, CreateView):
    model = Supplier
    form_class = SupplierForm
    template_name = 'supplier/supplier_form.html'
    success_url = reverse_lazy('supplier:supplier-list')

class SupplierUpdateView(LoginRequiredMixin, UpdateView):
    model = Supplier
    form_class = SupplierForm
    template_name = 'supplier/supplier_form.html'
    success_url = reverse_lazy('supplier:supplier-list')

class SupplierDeleteView(LoginRequiredMixin, DeleteView):
    model = Supplier
    template_name = 'supplier/supplier_confirm_delete.html'
    success_url = reverse_lazy('supplier:supplier-list')

# --- Supplier Account Views ---
class SupplierAccountListView(LoginRequiredMixin, ListView):
    model = Supplier
    template_name = 'supplier/supplier_account_list.html'
    context_object_name = 'suppliers'

class SupplierStatementView(LoginRequiredMixin, DetailView):
    model = Supplier
    template_name = 'supplier/supplier_statement.html'
    context_object_name = 'supplier'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        supplier = self.get_object()
        transactions = supplier.transactions.all().order_by('created_at')
        
        running_balance = 0
        transactions_with_balance = []
        for trans in transactions:
            running_balance += trans.amount
            transactions_with_balance.append({
                'transaction': trans,
                'running_balance': running_balance,
                'debit': trans.amount if trans.amount > 0 else 0,      # Purchase
                'credit': abs(trans.amount) if trans.amount < 0 else 0, # Payment
            })
        
        context['transactions_with_balance'] = transactions_with_balance
        context['payment_form'] = SupplierPaymentForm()
        return context

    def post(self, request, *args, **kwargs):
        supplier = self.get_object()
        form = SupplierPaymentForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                payment = form.save(commit=False)
                payment.supplier = supplier
                payment.transaction_type = 'PAYMENT'
                payment.amount = -abs(payment.amount) # Payments are negative
                payment.created_by = request.user
                payment.save()

                new_balance = SupplierTransaction.objects.filter(supplier=supplier).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
                supplier.balance = new_balance
                supplier.save()
            messages.success(request, "تم تسجيل الدفعة بنجاح.")
        else:
            messages.error(request, "حدث خطأ أثناء تسجيل الدفعة.")
        
        return redirect('supplier:supplier-statement', pk=supplier.pk)

# --- Purchase Order CRUD ---
class PurchaseOrderListView(LoginRequiredMixin, ListView):
    model = PurchaseOrder
    template_name = 'supplier/purchaseorder_list.html'
    paginate_by = 15

class PurchaseOrderDetailView(LoginRequiredMixin, DetailView):
    model = PurchaseOrder
    template_name = 'supplier/purchaseorder_detail.html'

class PurchaseOrderCreateView(LoginRequiredMixin, CreateView):
    model = PurchaseOrder
    form_class = PurchaseOrderForm
    template_name = 'supplier/purchaseorder_form.html'
    
    def get_success_url(self):
        return reverse_lazy('supplier:po-detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        if self.request.POST:
            data['items'] = PurchaseOrderItemFormSet(self.request.POST)
        else:
            data['items'] = PurchaseOrderItemFormSet()
        return data

    def form_valid(self, form):
        context = self.get_context_data()
        items = context['items']
        with transaction.atomic():
            form.instance.created_by = self.request.user
            self.object = form.save()
            if items.is_valid():
                items.instance = self.object
                items.save()
            else:
                return self.form_invalid(form)
        return super().form_valid(form)

class PurchaseOrderUpdateView(LoginRequiredMixin, UpdateView):
    model = PurchaseOrder
    form_class = PurchaseOrderForm
    template_name = 'supplier/purchaseorder_form.html'

    def get_success_url(self):
        return reverse_lazy('supplier:po-detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        if self.request.POST:
            data['items'] = PurchaseOrderItemFormSet(self.request.POST, instance=self.object)
        else:
            data['items'] = PurchaseOrderItemFormSet(instance=self.object)
        return data

    def form_valid(self, form):
        context = self.get_context_data()
        items = context['items']
        with transaction.atomic():
            self.object = form.save()
            if items.is_valid():
                items.save()
            else:
                return self.form_invalid(form)
        return super().form_valid(form)

class PurchaseOrderDeleteView(LoginRequiredMixin, DeleteView):
    model = PurchaseOrder
    template_name = 'supplier/purchaseorder_confirm_delete.html'
    success_url = reverse_lazy('supplier:po-list')

@login_required
def receive_purchase_order(request, pk):
    po = get_object_or_404(PurchaseOrder, pk=pk)
    if po.status != 'PENDING':
        messages.warning(request, "هذا الطلب ليس في حالة 'قيد الانتظار'.")
        return redirect('supplier:po-detail', pk=pk)

    try:
        with transaction.atomic():
            for item in po.items.all():
                # ... (inventory logic remains the same)
                inventory, created = Inventory.objects.get_or_create(
                    product=item.product,
                    warehouse=po.warehouse,
                    defaults={'quantity': 0}
                )
                inventory.quantity += item.quantity
                inventory.save()
                StockMovement.objects.create(
                    product=item.product,
                    warehouse=po.warehouse,
                    quantity=item.quantity,
                    movement_type='IN',
                    notes=f"استلام من طلب الشراء #{po.pk}",
                    user=request.user
                )
                product_to_update = item.product
                if product_to_update.cost_price != item.unit_cost:
                    product_to_update.cost_price = item.unit_cost
                    product_to_update.save()
                    ProductCostHistory.objects.create(
                        product=product_to_update,
                        cost_price=item.unit_cost
                    )
            
            po.status = 'COMPLETED'
            po.save()
            
            # Create a supplier transaction for the purchase
            SupplierTransaction.objects.create(
                supplier=po.supplier,
                transaction_type='PURCHASE',
                amount=po.total_cost, # Purchases are positive
                purchase_order=po,
                notes=f"فاتورة شراء رقم #{po.pk}",
                created_by=request.user
            )
            # Update supplier balance
            supplier = po.supplier
            new_balance = SupplierTransaction.objects.filter(supplier=supplier).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
            supplier.balance = new_balance
            supplier.save()
            
            messages.success(request, f"تم استلام طلب الشراء #{po.pk} وتحديث حساب المورد بنجاح.")

    except Exception as e:
        messages.error(request, f"حدث خطأ أثناء استلام الطلب: {e}")

    return redirect('supplier:po-detail', pk=pk)

def product_search_view(request):
    term = request.GET.get('term', '')
    products = Product.objects.filter(name__icontains=term)[:20] 
    results = [{"id": p.id, "text": f"{p.name} (SKU: {p.sku or 'N/A'})"} for p in products]
    return JsonResponse({"results": results})
