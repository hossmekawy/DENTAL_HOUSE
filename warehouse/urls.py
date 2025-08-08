from django.urls import path
from . import views

app_name = 'warehouse'

urlpatterns = [
    # Warehouse URLs
    path('warehouses/', views.WarehouseListView.as_view(), name='warehouse-list'),
    path('warehouses/new/', views.WarehouseCreateView.as_view(), name='warehouse-create'),
    path('warehouses/<int:pk>/', views.WarehouseDetailView.as_view(), name='warehouse-detail'),
    path('warehouses/<int:pk>/edit/', views.WarehouseUpdateView.as_view(), name='warehouse-update'),
    path('warehouses/<int:pk>/delete/', views.WarehouseDeleteView.as_view(), name='warehouse-delete'),

    # Category URLs
    path('categories/', views.CategoryListView.as_view(), name='category-list'),
    path('categories/new/', views.CategoryCreateView.as_view(), name='category-create'),
    path('categories/<int:pk>/edit/', views.CategoryUpdateView.as_view(), name='category-update'),
    path('categories/<int:pk>/delete/', views.CategoryDeleteView.as_view(), name='category-delete'),

    # Product URLs
    path('products/', views.ProductListView.as_view(), name='product-list'),
    path('products/new/', views.ProductCreateView.as_view(), name='product-create'),
    path('products/<int:pk>/', views.ProductDetailView.as_view(), name='product-detail'),
    path('products/<int:pk>/edit/', views.ProductUpdateView.as_view(), name='product-update'),
    path('products/<int:pk>/delete/', views.ProductDeleteView.as_view(), name='product-delete'),
    path('products/<int:pk>/profitability/', views.ProductProfitabilityView.as_view(), name='product-profitability'),


    # Transfer URLs
    path('transfers/', views.TransferListView.as_view(), name='transfer-list'),
    path('transfers/new-single/', views.SingleTransferView.as_view(), name='transfer-single'),
    path('transfers/new-bulk/', views.BulkTransferView.as_view(), name='transfer-bulk'),
    path('inventory-transaction/', views.InventoryTransactionView.as_view(), name='inventory-transaction'),

    # Stock Movement URLs
    path('movements/', views.StockMovementListView.as_view(), name='movement-list'),
    path('movements/new/', views.SingleStockMovementView.as_view(), name='movement-single'),
    path('movements/new-bulk/', views.BulkStockMovementView.as_view(), name='movement-bulk'), # New URL


    # AJAX URLs
    path('ajax/get-inventory/', views.get_inventory_for_warehouse, name='ajax-get-inventory'),
    path('ajax/process-bulk-transfer/', views.process_bulk_transfer, name='ajax-process-bulk-transfer'),
    path('ajax/process-bulk-movement/', views.process_bulk_movement, name='ajax-process-bulk-movement'), # New URL

]
