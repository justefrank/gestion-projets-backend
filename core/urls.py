from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import (
    RegisterViewSet,
    UserViewSet,
    ProjetViewSet,
    TacheViewSet,
    CommentaireViewSet,
    DocumentViewSet,
    DashboardViewSet,
    LogoutViewSet, 
)

# Le router génère automatiquement toutes les URLs CRUD
router = DefaultRouter()

# Syntaxe : router.register('prefix', ViewSet, basename)
router.register('register',     RegisterViewSet,    basename='register')
router.register('users',        UserViewSet,        basename='users')
router.register('projets',      ProjetViewSet,      basename='projets')
router.register('taches',       TacheViewSet,       basename='taches')
router.register('commentaires', CommentaireViewSet, basename='commentaires')
router.register('documents',    DocumentViewSet,    basename='documents')
router.register('dashboard',    DashboardViewSet,   basename='dashboard')
router.register('logout', LogoutViewSet, basename='logout')

urlpatterns = [
    path('', include(router.urls)),
]