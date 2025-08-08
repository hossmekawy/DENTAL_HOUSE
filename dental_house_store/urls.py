# dental_house_store/urls.py

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls', namespace='core')),
    path('users/', include('users.urls', namespace='users')),
    path('warehouse/', include('warehouse.urls', namespace='warehouse')),
    path('purchasing/', include('supplier.urls', namespace='supplier')),
    path('crm/', include('crm.urls', namespace='crm')),
    path('sales/', include('sales.urls', namespace='sales')),
    
    # Add this line to register the settings app's URLs
    path('settings/', include('settings.urls', namespace='settings')), 
]

if settings.DEBUG:
    # Add this line to serve static files
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    # This line serves user-uploaded media files
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)