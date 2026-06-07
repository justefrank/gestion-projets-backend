from django.shortcuts import render
from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth.models import User
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from .models import Projet, Tache, Commentaire, Document, MembreProjet
from .serializers import (
    UserSerializer, RegisterSerializer,
    ProjetSerializer, ProjetListSerializer,
    TacheSerializer, TacheListSerializer,
    CommentaireSerializer, DocumentSerializer,
    MembreProjetSerializer
)
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError


# ─────────────────────────────────────────────
# VUE AUTHENTIFICATION (Register)
# ─────────────────────────────────────────────
class RegisterViewSet(viewsets.ViewSet):
    """
    Endpoint pour créer un nouveau compte utilisateur.
    C'est la seule vue accessible sans être connecté.
    """
    permission_classes = [AllowAny]  # pas besoin de token JWT

    def create(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {'message': 'Compte créé avec succès'},
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ─────────────────────────────────────────────
# VUE USER
# ─────────────────────────────────────────────
class UserViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ReadOnlyModelViewSet → seulement GET (liste et détail).
    On ne veut pas qu'on puisse modifier les users via cette vue.
    """
    queryset           = User.objects.all()
    serializer_class   = UserSerializer
    permission_classes = [IsAuthenticated]
    filter_backends    = [filters.SearchFilter]
    search_fields      = ['username', 'email', 'first_name', 'last_name']

    @action(detail=False, methods=['get'])
    def me(self, request):
        """
        GET /api/users/me/
        Retourne les infos de l'utilisateur actuellement connecté.
        """
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


# ─────────────────────────────────────────────
# VUE PROJET
# ─────────────────────────────────────────────
class ProjetViewSet(viewsets.ModelViewSet):
    """
    ModelViewSet génère automatiquement ces endpoints :
    GET    /api/projets/         → liste des projets
    POST   /api/projets/         → créer un projet
    GET    /api/projets/{id}/    → détail d'un projet
    PUT    /api/projets/{id}/    → modifier un projet
    DELETE /api/projets/{id}/    → supprimer un projet
    """
    permission_classes = [IsAuthenticated]
    filter_backends    = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields   = ['statut', 'chef_projet']
    search_fields      = ['nom', 'description']
    ordering_fields    = ['date_debut', 'date_fin', 'created_at']

    def get_queryset(self):
        """
        Retourne uniquement les projets où l'utilisateur
        connecté est chef ou membre.
        """
        user = self.request.user
        return Projet.objects.filter(
            Q(chef_projet=user) | Q(membres__user=user)
        ).distinct()

    def get_serializer_class(self):
        """
        Utilise le serializer allégé pour les listes,
        et le serializer complet pour le détail.
        """
        if self.action == 'list':
            return ProjetListSerializer
        return ProjetSerializer

    def perform_create(self, serializer):
        """
        Quand on crée un projet, on définit automatiquement
        l'utilisateur connecté comme chef de projet.
        """
        serializer.save(chef_projet=self.request.user)

    @action(detail=True, methods=['get'])
    def dashboard(self, request, pk=None):
        """
        GET /api/projets/{id}/dashboard/
        Retourne les statistiques d'un projet spécifique.
        """
        projet = self.get_object()
        taches = projet.taches.all()

        data = {
            'total_taches'    : taches.count(),
            'a_faire'         : taches.filter(statut='A_FAIRE').count(),
            'en_cours'        : taches.filter(statut='EN_COURS').count(),
            'en_revision'     : taches.filter(statut='EN_REVISION').count(),
            'terminees'       : taches.filter(statut='TERMINE').count(),
            'progression'     : projet.progression(),
            'taches_urgentes' : taches.filter(priorite='URGENTE').count(),
        }
        return Response(data)

    @action(detail=True, methods=['post'])
    def ajouter_membre(self, request, pk=None):
        """
        POST /api/projets/{id}/ajouter_membre/
        Ajoute un membre à un projet.
        """
        projet = self.get_object()

        # Vérifier que c'est le chef de projet qui fait la demande
        if projet.chef_projet != request.user:
            return Response(
                {'erreur': 'Seul le chef de projet peut ajouter des membres'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = MembreProjetSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(projet=projet)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ─────────────────────────────────────────────
# VUE TÂCHE
# ─────────────────────────────────────────────
class TacheViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    filter_backends    = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields   = ['statut', 'priorite', 'assignee', 'projet']
    search_fields      = ['titre', 'description']
    ordering_fields    = ['date_limite', 'priorite', 'created_at']

    def get_queryset(self):
        """
        Retourne les tâches des projets où l'utilisateur est membre.
        """
        user = self.request.user
        return Tache.objects.filter(
            Q(projet__chef_projet=user) | Q(projet__membres__user=user)
        ).distinct()

    def get_serializer_class(self):
        if self.action == 'list':
            return TacheListSerializer
        return TacheSerializer

    @action(detail=False, methods=['get'])
    def mes_taches(self, request):
        """
        GET /api/taches/mes_taches/
        Retourne uniquement les tâches assignées à l'utilisateur connecté.
        """
        taches = Tache.objects.filter(assignee=request.user)
        serializer = TacheListSerializer(taches, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def en_retard(self, request):
        """
        GET /api/taches/en_retard/
        Retourne les tâches non terminées dont la date limite est dépassée.
        """
        from django.utils import timezone
        taches = self.get_queryset().filter(
            date_limite__lt=timezone.now().date()
        ).exclude(statut='TERMINE')
        serializer = TacheListSerializer(taches, many=True)
        return Response(serializer.data)


# ─────────────────────────────────────────────
# VUE COMMENTAIRE
# ─────────────────────────────────────────────
class CommentaireViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    filter_backends    = [DjangoFilterBackend]
    filterset_fields   = ['tache']

    def get_queryset(self):
        return Commentaire.objects.filter(
            Q(tache__projet__chef_projet=self.request.user) |
            Q(tache__projet__membres__user=self.request.user)
        ).distinct()

    def get_serializer_class(self):
        return CommentaireSerializer

    def perform_create(self, serializer):
        """L'auteur est automatiquement l'utilisateur connecté."""
        serializer.save(auteur=self.request.user)


# ─────────────────────────────────────────────
# VUE DOCUMENT
# ─────────────────────────────────────────────
class DocumentViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    filter_backends    = [DjangoFilterBackend]
    filterset_fields   = ['projet', 'tache']

    def get_queryset(self):
        return Document.objects.filter(
            Q(projet__chef_projet=self.request.user) |
            Q(projet__membres__user=self.request.user)
        ).distinct()

    def get_serializer_class(self):
        return DocumentSerializer

    def perform_create(self, serializer):
        """
        Quand on upload un document, on :
        1. Définit automatiquement l'uploader
        2. Calcule et sauvegarde la taille du fichier
        """
        fichier = self.request.FILES.get('fichier')
        taille  = fichier.size if fichier else 0
        serializer.save(
            uploaded_by=self.request.user,
            taille=taille
        )


# ─────────────────────────────────────────────
# VUE TABLEAU DE BORD GLOBAL
# ─────────────────────────────────────────────
class DashboardViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    def list(self, request):
        """
        GET /api/dashboard/
        Retourne les statistiques globales pour l'utilisateur connecté.
        """
        from django.utils import timezone
        user     = request.user
        projets  = Projet.objects.filter(
            Q(chef_projet=user) | Q(membres__user=user)
        ).distinct()

        taches   = Tache.objects.filter(
            Q(projet__chef_projet=user) | Q(projet__membres__user=user)
        ).distinct()

        today    = timezone.now().date()

        data = {
            # Stats projets
            'total_projets'     : projets.count(),
            'projets_en_cours'  : projets.filter(statut='EN_COURS').count(),
            'projets_termines'  : projets.filter(statut='TERMINE').count(),
            'projets_en_retard' : projets.filter(
                                    date_fin__lt=today
                                  ).exclude(statut='TERMINE').count(),

            # Stats tâches
            'total_taches'      : taches.count(),
            'mes_taches'        : taches.filter(assignee=user).count(),
            'taches_urgentes'   : taches.filter(
                                    priorite='URGENTE'
                                  ).exclude(statut='TERMINE').count(),
            'taches_en_retard'  : taches.filter(
                                    date_limite__lt=today
                                  ).exclude(statut='TERMINE').count(),

            # Répartition tâches par statut (pour le graphique)
            'repartition_taches': {
                'a_faire'    : taches.filter(statut='A_FAIRE').count(),
                'en_cours'   : taches.filter(statut='EN_COURS').count(),
                'en_revision': taches.filter(statut='EN_REVISION').count(),
                'termine'    : taches.filter(statut='TERMINE').count(),
            }
        }
        return Response(data)
    
    # ─────────────────────────────────────────────
# VUE LOGOUT
# ─────────────────────────────────────────────
class LogoutViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    def create(self, request):
        """
        POST /api/logout/
        Invalide le refresh token → l'utilisateur est déconnecté.
        Même si quelqu'un vole l'access token, il expirera dans 60 min.
        """
        try:
            refresh_token = request.data.get('refresh')
            token = RefreshToken(refresh_token)
            token.blacklist()  # met le token en liste noire
            return Response(
                {'message': 'Déconnexion réussie'},
                status=status.HTTP_200_OK
            )
        except TokenError:
            return Response(
                {'erreur': 'Token invalide'},
                status=status.HTTP_400_BAD_REQUEST
            )

