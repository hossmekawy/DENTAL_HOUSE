from django.urls import path
from . import views

app_name = 'supplier'

urlpatterns = [
    # Supplier URLs
    path('suppliers/', views.SupplierListView.as_view(), name='supplier-list'),
    path('suppliers/new/', views.SupplierCreateView.as_view(), name='supplier-create'),
    path('suppliers/<int:pk>/', views.SupplierDetailView.as_view(), name='supplier-detail'),
    path('suppliers/<int:pk>/edit/', views.SupplierUpdateView.as_view(), name='supplier-update'),
    path('suppliers/<int:pk>/delete/', views.SupplierDeleteView.as_view(), name='supplier-delete'),

    # Supplier Account URLs
    path('accounts/', views.SupplierAccountListView.as_view(), name='supplier-account-list'),
    path('accounts/<int:pk>/statement/', views.SupplierStatementView.as_view(), name='supplier-statement'),

    # Purchase Order URLs
    path('purchase-orders/', views.PurchaseOrderListView.as_view(), name='po-list'),
    path('purchase-orders/new/', views.PurchaseOrderCreateView.as_view(), name='po-create'),
    path('purchase-orders/<int:pk>/', views.PurchaseOrderDetailView.as_view(), name='po-detail'),
    path('purchase-orders/<int:pk>/edit/', views.PurchaseOrderUpdateView.as_view(), name='po-update'),
    path('purchase-orders/<int:pk>/delete/', views.PurchaseOrderDeleteView.as_view(), name='po-delete'),
    path('purchase-orders/<int:pk>/receive/', views.receive_purchase_order, name='po-receive'),
    path('search/products/', views.product_search_view, name='product-search'),
]
