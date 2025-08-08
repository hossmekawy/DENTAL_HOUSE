from django.urls import path
from . import views

app_name = 'sales'

urlpatterns = [
    path('pos/', views.POSView.as_view(), name='pos'),
    path('ajax/process-sale/', views.ProcessSaleView.as_view(), name='ajax-process-sale'),
    path('invoice/<int:sale_id>/', views.InvoiceView.as_view(), name='generate-invoice'),
    path('returns/find/', views.FindSaleForReturnView.as_view(), name='find-sale-for-return'),
    path('returns/create/<int:sale_id>/', views.CreateReturnView.as_view(), name='create-return'),
    path('sale-list/', views.SaleListView.as_view(), name='sale-list'),
    path('update-status/<int:pk>/', views.UpdateSaleStatusView.as_view(), name='update-sale-status'),
    path('reports/', views.SalesReportView.as_view(), name='sales-report'),
]
