from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Projet, Tache, Commentaire, Document, MembreProjet


# ─────────────────────────────────────────────
# SERIALIZER USER
# ─────────────────────────────────────────────
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model  = User
        # On expose uniquement ces champs (jamais le mot de passe !)
        fields = ['id', 'username', 'email', 'first_name', 'last_name']


class RegisterSerializer(serializers.ModelSerializer):
    """Serializer spécial pour la création de compte"""

    # Ce champ existe dans le serializer mais pas dans le modèle
    # write_only=True → il est accepté en entrée mais jamais renvoyé
    password = serializers.CharField(write_only=True)

    class Meta:
        model  = User
        fields = ['id', 'username','email', 'password', 'first_name', 'last_name']

    def create(self, validated_data):
        """
        On surcharge create() pour hasher le mot de passe.
        Sans ça, le mot de passe serait stocké en clair dans MySQL !
        """
        user = User.objects.create_user(**validated_data)
        return user


# ─────────────────────────────────────────────
# SERIALIZER MEMBRE PROJET
# ─────────────────────────────────────────────
class MembreProjetSerializer(serializers.ModelSerializer):
    # On imbrique le UserSerializer pour avoir les infos du user
    # read_only=True → ce champ est calculé, pas envoyé par le client
    user_detail = UserSerializer(source='user', read_only=True)

    class Meta:
        model  = MembreProjet
        fields = ['id', 'projet', 'user', 'user_detail', 'role']


# ─────────────────────────────────────────────
# SERIALIZER COMMENTAIRE
# ─────────────────────────────────────────────
class CommentaireSerializer(serializers.ModelSerializer):
    auteur_detail = UserSerializer(source='auteur', read_only=True)

    class Meta:
        model  = Commentaire
        fields = ['id', 'tache', 'auteur', 'auteur_detail', 'contenu', 'created_at']
        # auteur est rempli automatiquement avec l'utilisateur connecté
        read_only_fields = ['auteur', 'created_at']


# ─────────────────────────────────────────────
# SERIALIZER DOCUMENT
# ─────────────────────────────────────────────
class DocumentSerializer(serializers.ModelSerializer):
    uploaded_by_detail = UserSerializer(source='uploaded_by', read_only=True)

    class Meta:
        model  = Document
        fields = [
            'id', 'projet', 'tache', 'nom',
            'fichier', 'taille', 'uploaded_by',
            'uploaded_by_detail', 'created_at'
        ]
        read_only_fields = ['uploaded_by', 'created_at']


# ─────────────────────────────────────────────
# SERIALIZER TÂCHE
# ─────────────────────────────────────────────
class TacheSerializer(serializers.ModelSerializer):
    assignee_detail  = UserSerializer(source='assignee', read_only=True)
    commentaires     = CommentaireSerializer(many=True, read_only=True)
    documents        = DocumentSerializer(many=True, read_only=True)

    class Meta:
        model  = Tache
        fields = [
            'id', 'projet', 'titre', 'description',
            'priorite', 'statut', 'date_limite',
            'assignee', 'assignee_detail',
            'commentaires', 'documents',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class TacheListSerializer(serializers.ModelSerializer):
    """
    Version allégée pour les listes — sans commentaires ni documents.
    Evite de charger trop de données quand on liste toutes les tâches.
    """
    assignee_detail = UserSerializer(source='assignee', read_only=True)

    class Meta:
        model  = Tache
        fields = [
            'id', 'projet', 'titre', 'priorite',
            'statut', 'date_limite', 'assignee_detail'
        ]


# ─────────────────────────────────────────────
# SERIALIZER PROJET
# ─────────────────────────────────────────────
class ProjetSerializer(serializers.ModelSerializer):
    chef_projet_detail = UserSerializer(source='chef_projet', read_only=True)
    membres            = MembreProjetSerializer(many=True, read_only=True)
    taches             = TacheListSerializer(many=True, read_only=True)
    documents          = DocumentSerializer(many=True, read_only=True)

    # On appelle la méthode progression() du modèle
    progression        = serializers.SerializerMethodField()

    class Meta:
        model  = Projet
        fields = [
            'id', 'nom', 'description',
            'date_debut', 'date_fin', 'statut',
            'chef_projet', 'chef_projet_detail',
            'membres', 'taches', 'documents',
            'progression', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']

    def get_progression(self, obj):
        """Appelle la méthode progression() définie dans le modèle"""
        return obj.progression()


class ProjetListSerializer(serializers.ModelSerializer):
    """
    Version allégée pour la liste des projets.
    Sans les tâches et documents pour éviter des requêtes lourdes.
    """
    chef_projet_detail = UserSerializer(source='chef_projet', read_only=True)
    progression        = serializers.SerializerMethodField()

    class Meta:
        model  = Projet
        fields = [
            'id', 'nom', 'statut',
            'date_debut', 'date_fin',
            'chef_projet_detail', 'progression'
        ]

    def get_progression(self, obj):
        return obj.progression()