from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path('', RedirectView.as_view(url='/stats/', permanent=False)),
    path('admin/', admin.site.urls),
    path('', include('apps.core.urls')),
    path('eleves/', include('apps.eleves.urls')),
    path('emploi-du-temps/', include('apps.emploi_du_temps.urls')),
    path('presences/', include('apps.presences.urls')),
    path('notes/', include('apps.notes.urls')),
    path('personnel/', include('apps.personnel.urls')),
    path('paie/', include('apps.paie.urls')),
    path('scolarite/', include('apps.scolarite.urls')),
    path('communication/', include('apps.communication.urls')),
    path('bibliotheque/', include('apps.bibliotheque.urls')),
    path('stats/', include('apps.statistiques.urls')),
    # Nouveaux modules
    path('examens/', include('apps.examens.urls')),
    path('discipline/', include('apps.discipline.urls')),
    path('communication/sms/', include('apps.communication.urls')),
    path('api/v1/', include('apps.core.api_urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    import debug_toolbar
    urlpatterns = [path('__debug__/', include(debug_toolbar.urls))] + urlpatterns
