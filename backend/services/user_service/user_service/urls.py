from django.contrib import admin
from django.urls import path, include, re_path
from django.views.generic import TemplateView
from django.views.static import serve
from django.conf import settings

# Répertoire racine des fichiers statiques frontend (local ou conteneur)
FRONTEND_ASSET_ROOT = (
    settings.BASE_DIR / 'static'
    if (settings.BASE_DIR / 'static').exists()
    else settings.PROJECT_ROOT
)

urlpatterns = [
    # Django Admin Backend (déplacé sous /django-admin/ pour laisser /admin à admin.html)
    path('django-admin/', admin.site.urls),

    # API Microservice 1 : Auth & Users
    path('api/v1/auth/', include('accounts.urls')),

    # Pages Frontend via Django Templates (avec et sans .html, identique à Firebase Hosting)
    path('', TemplateView.as_view(template_name='index.html'), name='home'),
    path('index.html', TemplateView.as_view(template_name='index.html'), name='index_html'),
    path('patient', TemplateView.as_view(template_name='patient.html'), name='patient'),
    path('patient/', TemplateView.as_view(template_name='patient.html'), name='patient_slash'),
    path('patient.html', TemplateView.as_view(template_name='patient.html'), name='patient_html'),
    path('medecin', TemplateView.as_view(template_name='medecin.html'), name='medecin'),
    path('medecin/', TemplateView.as_view(template_name='medecin.html'), name='medecin_slash'),
    path('medecin.html', TemplateView.as_view(template_name='medecin.html'), name='medecin_html'),
    path('doctor', TemplateView.as_view(template_name='doctor.html'), name='doctor'),
    path('doctor/', TemplateView.as_view(template_name='doctor.html'), name='doctor_slash'),
    path('doctor.html', TemplateView.as_view(template_name='doctor.html'), name='doctor_html'),
    path('admin', TemplateView.as_view(template_name='admin.html'), name='portal_admin'),
    path('admin/', TemplateView.as_view(template_name='admin.html'), name='portal_admin_slash'),
    path('admin.html', TemplateView.as_view(template_name='admin.html'), name='portal_admin_html'),

    # Fichiers statiques et PWA servis à la racine pour compatibilité totale avec Firebase
    re_path(
        r'^(?P<path>(?:app|patient-app|data|firebase-config|sw)\.js|styles\.css|manifest\.json|(?:logo|icon-192|icon-512)\.png)$',
        serve,
        {'document_root': FRONTEND_ASSET_ROOT},
    ),
]
