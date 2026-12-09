import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("aa_kanban", "0029_board_ticket_close_behavior"),
    ]

    operations = [
        migrations.CreateModel(
            name="GroupTicketRule",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "on_join",
                    models.BooleanField(
                        default=True,
                        help_text="Open a ticket when someone joins the group.",
                    ),
                ),
                (
                    "on_leave",
                    models.BooleanField(
                        default=True,
                        help_text="Open a ticket when someone leaves the group.",
                    ),
                ),
                (
                    "action",
                    models.CharField(
                        blank=True,
                        default="",
                        help_text="What to do in-game, e.g. 'Factory Manager role'.",
                        max_length=255,
                    ),
                ),
                ("enabled", models.BooleanField(default=True)),
                (
                    "group",
                    models.ForeignKey(
                        help_text="Auth group to watch.",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="kanban_ticket_rules",
                        to="auth.group",
                    ),
                ),
                (
                    "team",
                    models.ForeignKey(
                        help_text="Team that gets the ticket, on its ticket board.",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="group_ticket_rules",
                        to="aa_kanban.kanbanteam",
                    ),
                ),
            ],
            options={
                "verbose_name": "Group ticket rule",
                "verbose_name_plural": "Group ticket rules",
                "ordering": ["group__name", "team__name"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("group", "team"), name="unique_group_ticket_rule"
                    )
                ],
            },
        ),
    ]
