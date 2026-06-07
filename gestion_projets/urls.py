from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    # Interface admin Django
    path('admin/', admin.site.urls),

    # Authentification JWT
    # POST /api/token/         → login (envoie username + password, reçoit token)
    # POST /api/token/refresh/ → renouveler le token expiré
    path('api/token/',         TokenObtainPairView.as_view(),  name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(),     name='token_refresh'),

    # Toutes les URLs de notre app core
    path('api/', include('core.urls')),
]

# Permet de servir les fichiers uploadés en développement
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)