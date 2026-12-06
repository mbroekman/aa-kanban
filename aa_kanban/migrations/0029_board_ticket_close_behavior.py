from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("aa_kanban", "0028_board_own_cards_only"),
    ]

    operations = [
        migrations.AddField(
            model_name="board",
            name="ticket_close_behavior",
            field=models.CharField(
                choices=[
                    ("stay_open", "Stay open"),
                    ("auto_close", "Automatically close tickets"),
                    ("ask", "Ask if to close the ticket"),
                ],
                default="auto_close",
                help_text=(
                    "How Discord ticket threads are handled when a card is moved to the last column."
                ),
                max_length=20,
            ),
        ),
    ]
