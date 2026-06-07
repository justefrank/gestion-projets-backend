from django.db import models
from django.contrib.auth.models import User


# ─────────────────────────────────────────────
# MODÈLE PROJET
# ─────────────────────────────────────────────
class Projet(models.Model):

    # Les différents statuts possibles d'un projet
    class Statut(models.TextChoices):
        EN_ATTENTE = 'EN_ATTENTE', 'En attente'
        EN_COURS   = 'EN_COURS',   'En cours'
        TERMINE    = 'TERMINE',    'Terminé'
        ANNULE     = 'ANNULE',     'Annulé'

    nom         = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    date_debut  = models.DateField()
    date_fin    = models.DateField()
    statut      = models.CharField(
                    max_length=20,
                    choices=Statut.choices,
                    default=Statut.EN_ATTENTE
                  )

    # Le chef de projet — si supprimé, ses projets restent (SET_NULL)
    chef_projet = models.ForeignKey(
                    User,
                    on_delete=models.SET_NULL,
                    null=True,
                    related_name='projets_diriges'
                  )

    created_at  = models.DateTimeField(auto_now_add=True)  # date de création automatique
    updated_at  = models.DateTimeField(auto_now=True)      # date de modification automatique

    def progression(self):
        """Calcule le % de tâches terminées dans ce projet"""
        total = self.taches.count()
        if total == 0:
            return 0
        terminees = self.taches.filter(statut='TERMINE').count()
        return round((terminees / total) * 100)

    def __str__(self):
        return self.nom

    class Meta:
        ordering = ['-created_at']  # les plus récents en premier
        verbose_name = 'Projet'
        verbose_name_plural = 'Projets'


# ─────────────────────────────────────────────
# MODÈLE MEMBRE PROJET (liaison User ↔ Projet)
# ─────────────────────────────────────────────
class MembreProjet(models.Model):

    class Role(models.TextChoices):
        DEVELOPPEUR = 'DEVELOPPEUR', 'Développeur'
        DESIGNER    = 'DESIGNER',    'Designer'
        TESTEUR     = 'TESTEUR',     'Testeur'
        CHEF        = 'CHEF',        'Chef de projet'

    projet = models.ForeignKey(
                Projet,
                on_delete=models.CASCADE,      # si projet supprimé → membre supprimé
                related_name='membres'
             )
    user   = models.ForeignKey(
                User,
                on_delete=models.CASCADE,      # si user supprimé → membre supprimé
                related_name='projets_membres'
             )
    role   = models.CharField(
                max_length=20,
                choices=Role.choices,
                default=Role.DEVELOPPEUR
             )

    class Meta:
        # Un user ne peut pas être membre deux fois du même projet
        unique_together = ('projet', 'user')
        verbose_name = 'Membre du projet'

    def __str__(self):
        return f"{self.user.username} → {self.projet.nom}"


# ─────────────────────────────────────────────
# MODÈLE TÂCHE
# ─────────────────────────────────────────────
class Tache(models.Model):

    class Statut(models.TextChoices):
        A_FAIRE     = 'A_FAIRE',     'À faire'
        EN_COURS    = 'EN_COURS',    'En cours'
        EN_REVISION = 'EN_REVISION', 'En révision'
        TERMINE     = 'TERMINE',     'Terminé'

    class Priorite(models.TextChoices):
        FAIBLE  = 'FAIBLE',  'Faible'
        NORMALE = 'NORMALE', 'Normale'
        HAUTE   = 'HAUTE',   'Haute'
        URGENTE = 'URGENTE', 'Urgente'

    projet      = models.ForeignKey(
                    Projet,
                    on_delete=models.CASCADE,  # si projet supprimé → tâches supprimées
                    related_name='taches'      # permet projet.taches.all()
                  )
    titre       = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    priorite    = models.CharField(
                    max_length=10,
                    choices=Priorite.choices,
                    default=Priorite.NORMALE
                  )
    statut      = models.CharField(
                    max_length=15,
                    choices=Statut.choices,
                    default=Statut.A_FAIRE
                  )
    date_limite = models.DateField(null=True, blank=True)

    # La tâche est assignée à un membre du projet
    assignee    = models.ForeignKey(
                    User,
                    on_delete=models.SET_NULL,
                    null=True,
                    blank=True,
                    related_name='taches_assignees'
                  )

    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.titre} ({self.projet.nom})"

    class Meta:
        ordering = ['-priorite', 'date_limite']
        verbose_name = 'Tâche'
        verbose_name_plural = 'Tâches'


# ─────────────────────────────────────────────
# MODÈLE COMMENTAIRE
# ─────────────────────────────────────────────
class Commentaire(models.Model):

    tache   = models.ForeignKey(
                Tache,
                on_delete=models.CASCADE,  # si tâche supprimée → commentaires supprimés
                related_name='commentaires'
              )
    auteur  = models.ForeignKey(
                User,
                on_delete=models.CASCADE,
                related_name='commentaires'
              )
    contenu = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Commentaire de {self.auteur.username} sur {self.tache.titre}"

    class Meta:
        ordering = ['created_at']
        verbose_name = 'Commentaire'


# ─────────────────────────────────────────────
# MODÈLE DOCUMENT
# ─────────────────────────────────────────────
def upload_path(instance, filename):
    """
    Définit où stocker le fichier uploadé.
    Ex: media/projets/5/rapport.pdf
    """
    return f'projets/{instance.projet.id}/{filename}'


class Document(models.Model):

    projet    = models.ForeignKey(
                  Projet,
                  on_delete=models.CASCADE,
                  related_name='documents'
                )
    # La tâche est optionnelle — un doc peut être lié à un projet sans tâche
    tache     = models.ForeignKey(
                  Tache,
                  on_delete=models.SET_NULL,
                  null=True,
                  blank=True,
                  related_name='documents'
                )
    nom       = models.CharField(max_length=200)
    fichier   = models.FileField(upload_to=upload_path)
    taille    = models.PositiveIntegerField(help_text='Taille en octets')
    uploaded_by = models.ForeignKey(
                    User,
                    on_delete=models.SET_NULL,
                    null=True,
                    related_name='documents'
                  )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nom} ({self.projet.nom})"

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Document'
