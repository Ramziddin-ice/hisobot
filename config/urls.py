from django.contrib import admin
from django.urls import path, include

admin.site.site_header = "Kommunal Xizmatlar Boshqaruvi"
admin.site.site_title = "Kommunal Admin"
admin.site.index_title = "Bosh sahifa"

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('kommunal.urls')),
]
