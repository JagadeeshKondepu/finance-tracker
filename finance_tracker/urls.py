from django.contrib import admin
from django.urls import path, include
from core.views import landing_view

from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('core.urls')),                # DRF API routes
    path('accounts/', include('allauth.urls')),        # Google OAuth & auth
    path('', landing_view, name='landing'),            # Landing page
    path('', include('core.urls')),                    # Core app views (dashboard, budgets, etc.)
]

# ✅ Serve media files (receipts) in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
