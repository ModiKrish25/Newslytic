# news_analyzer/urls.py

from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    # Any request to the root URL will be handled by the 'core' app's urls.py
    path('', include('core.urls')), 
]