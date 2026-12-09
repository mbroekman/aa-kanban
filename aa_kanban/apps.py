from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class AaKanbanConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "aa_kanban"
    label = "aa_kanban"
    verbose_name = _("Kanban")

    def ready(self):
        from .group_tickets import connect_signals

        connect_signals()
