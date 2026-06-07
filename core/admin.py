from django.contrib import admin
from .models import Projet, Tache, Commentaire, Document, MembreProjet

@admin.register(Projet)
class ProjetAdmin(admin.ModelAdmin):
    list_display  = ['nom', 'chef_projet', 'statut', 'date_debut', 'date_fin', 'progression']
    list_filter   = ['statut']
    search_fields = ['nom']

@admin.register(Tache)
class TacheAdmin(admin.ModelAdmin):
    list_display  = ['titre', 'projet', 'assignee', 'priorite', 'statut', 'date_limite']
    list_filter   = ['statut', 'priorite']
    search_fields = ['titre']

@admin.register(MembreProjet)
class MembreProjetAdmin(admin.ModelAdmin):
    list_display = ['user', 'projet', 'role']

@admin.register(Commentaire)
class CommentaireAdmin(admin.ModelAdmin):
    list_display = ['auteur', 'tache', 'created_at']

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ['nom', 'projet', 'tache', 'uploaded_by', 'created_at']

