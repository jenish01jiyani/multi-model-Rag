from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/rag/', include('rag.urls')),
    path('', TemplateView.as_view(template_name='rag/chat.html'), name='chat'),
]
