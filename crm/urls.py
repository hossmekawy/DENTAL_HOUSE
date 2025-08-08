from django.urls import path
from . import views

app_name = 'crm'

urlpatterns = [
    path('customers/', views.CustomerListView.as_view(), name='customer-list'),
    path('customers/pdf/', views.CustomerListPDFView.as_view(), name='customer-list-pdf'), # New URL

    path('customers/new/', views.CustomerCreateView.as_view(), name='customer-create'),
    path('customers/<int:pk>/', views.CustomerDetailView.as_view(), name='customer-detail'),
    path('customers/<int:pk>/edit/', views.CustomerUpdateView.as_view(), name='customer-update'),
    path('customers/<int:pk>/delete/', views.CustomerDeleteView.as_view(), name='customer-delete'),
    path('accounts/', views.CustomerAccountListView.as_view(), name='customer-account-list'),
    path('accounts/<int:pk>/statement/', views.CustomerStatementView.as_view(), name='customer-statement'),

    path('ajax/search-customers/', views.search_customers, name='ajax-search-customers'),
    path('ajax/create-customer/', views.create_customer_ajax, name='ajax-create-customer'),
]
