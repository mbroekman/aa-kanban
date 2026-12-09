"""Models for aa_kanban."""

from django.contrib.auth.models import AnonymousUser, Group, User
from django.db import models
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _


class General(models.Model):
    """Meta model for app permissions."""

    class Meta:
        managed = False
        default_permissions = ()
        permissions = (
            ("basic_access", "Can access this app"),
            ("manage_boards", "Can manage kanban boards"),
            ("create_ticket", "Can submit tickets"),
        )


class BoardQuerySet(models.QuerySet):
    """Custom queryset for Board model."""

    def visible_to(self, user: User | AnonymousUser):
        """Filter boards visible to the given user."""
        if not user.is_authenticated:
            return self.none()
        if user.is_superuser:
            return self.all()
        user_kanban_groups = KanbanGroup.objects.filter(
            models.Q(members=user) | models.Q(groups__in=user.groups.all())
        ).distinct()
        access = (
            models.Q(view_groups__in=user_kanban_groups)
            | models.Q(write_groups__in=user_kanban_groups)
            | models.Q(created_by=user)
        )
        if user.has_perm("aa_kanban.basic_access"):
            access |= models.Q(is_members_board=True)
        return self.filter(access).distinct()

    def active(self):
        """Boards that are not archived."""
        return self.filter(is_archived=False)


class KanbanGroup(models.Model):
    """Custom group model for aa_kanban access management."""

    name = models.CharField(max_length=255, unique=True)
    members = models.ManyToManyField(
        User,
        blank=True,
        related_name="kanban_groups",
    )
    groups = models.ManyToManyField(
        Group,
        blank=True,
        related_name="kanban_groups",
        help_text=_("Auth groups that belong to this Kanban group."),
    )
    can_manage_boards = models.BooleanField(
        default=False,
        help_text=_("Members of this group can manage Kanban settings and boards."),
    )

    class Meta:
        verbose_name = _("Kanban Group")
        verbose_name_plural = _("Kanban Groups")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class KanbanTeam(models.Model):
    """Team model exclusively used for ticket/card assignments."""

    name = models.CharField(max_length=255, unique=True)
    members = models.ManyToManyField(
        User,
        blank=True,
        related_name="kanban_ticket_teams",
        help_text=_("Members of this team."),
    )
    groups = models.ManyToManyField(
        Group,
        blank=True,
        related_name="kanban_ticket_teams",
        help_text=_("Auth groups that belong to this team."),
    )
    discord_role_id = models.BigIntegerField(
        blank=True,
        null=True,
        help_text=_(
            "Optional Discord Role ID to ping when a ticket is assigned to this team."
        ),
    )
    ticket_board = models.ForeignKey(
        "Board",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teams",
        help_text=_("The Kanban board where tickets for this team will be created."),
    )

    def get_all_members(self):
        """Get all distinct users who are either direct members or belong to linked auth groups."""
        return User.objects.filter(
            models.Q(pk__in=self.members.values_list("pk", flat=True))
            | models.Q(groups__in=self.groups.all())
        ).distinct()

    class Meta:
        verbose_name = _("Kanban Team")
        verbose_name_plural = _("Kanban Teams")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class KanbanSetting(models.Model):
    """Global settings for aa_kanban."""

    board_creation_webhook = models.URLField(
        blank=True,
        null=True,
        help_text=_("Discord Webhook URL for global board creation notifications."),
    )
    members_page_name = models.CharField(
        max_length=50,
        default="Member Boards",
        help_text=_("Name of the members page in the Auth menu."),
    )

    class Meta:
        verbose_name = _("Kanban Setting")
        verbose_name_plural = _("Kanban Settings")

    def __str__(self) -> str:
        return "Global Kanban Settings"

    def save(self, *args, **kwargs):
        # Ensure only one instance exists (singleton pattern)
        if not self.pk and KanbanSetting.objects.exists():
            return
        super().save(*args, **kwargs)

    @classmethod
    def get_settings(cls):
        """Get the singleton settings instance, creating it if it doesn't exist."""
        settings, _ = cls.objects.get_or_create(pk=1)
        return settings


class Board(models.Model):
    """Kanban board."""

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    description = models.TextField(blank=True)

    discord_webhook_cards = models.URLField(
        blank=True,
        null=True,
        help_text=_(
            "Discord Webhook URL for card movement notifications on this board."
        ),
    )
    discord_ticket_channel_id = models.BigIntegerField(
        blank=True,
        null=True,
        help_text=_(
            "Discord Channel ID where ticket threads will be created for this board."
        ),
    )
    discord_alert_channel_id = models.BigIntegerField(
        blank=True,
        null=True,
        help_text=_(
            "Discord Channel ID for stale card alerts. If blank, falls back to ticket channel."
        ),
    )
    discord_alert_webhook = models.URLField(
        blank=True,
        null=True,
        help_text=_(
            "Discord Webhook URL for stale card alerts. If blank, falls back to card movement webhook."
        ),
    )
    stale_card_alert_hours = models.PositiveIntegerField(
        default=0,
        help_text=_(
            "Hours of inactivity after which cards trigger an alert (0 to disable)."
        ),
    )
    stale_card_repeat_hours = models.PositiveIntegerField(
        default=24,
        help_text=_(
            "Hours between reminder alerts for a still inactive card (0 for one-time alert only)."
        ),
    )
    is_ticket_board = models.BooleanField(
        default=False,
        help_text=_("Allow members to submit tickets to this board."),
    )
    archive_after_days = models.PositiveIntegerField(
        default=0,
        help_text=_(
            "Days a card may sit in the last list before auto-archiving (0 to disable)."
        ),
    )

    class ThreadCloseBehavior(models.TextChoices):
        STAY_OPEN = "stay_open", _("Stay open")
        AUTO_CLOSE = "auto_close", _("Automatically close tickets")
        ASK = "ask", _("Ask if to close the ticket")

    ticket_close_behavior = models.CharField(
        max_length=20,
        choices=ThreadCloseBehavior.choices,
        default=ThreadCloseBehavior.AUTO_CLOSE,
        help_text=_(
            "How Discord ticket threads are handled when a card is moved to the "
            "last column."
        ),
    )
    is_members_board = models.BooleanField(
        default=False,
        help_text=_(
            "Show this board on the members page instead of the management "
            "dashboard. Everyone with Kanban access can view it; only its write "
            "groups can change it."
        ),
    )
    own_cards_only = models.BooleanField(
        default=False,
        help_text=_(
            "Readers only see the cards they created or are assigned to, and can "
            "add cards in the first column. Write groups and board managers see "
            "all cards."
        ),
    )
    is_archived = models.BooleanField(
        default=False,
        help_text=_(
            "An archived board is hidden from the dashboards and read-only. "
            "Only board managers can open and restore it."
        ),
    )
    archived_at = models.DateTimeField(null=True, blank=True)

    view_groups = models.ManyToManyField(
        KanbanGroup,
        blank=True,
        related_name="kanban_view_boards",
        help_text=_("Kanban groups that have read-only access to this board."),
    )
    write_groups = models.ManyToManyField(
        KanbanGroup,
        blank=True,
        related_name="kanban_write_boards",
        help_text=_("Kanban groups that have write/mutation access to this board."),
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = BoardQuerySet.as_manager()

    class Meta:
        verbose_name = _("Board")
        verbose_name_plural = _("Boards")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs) -> None:
        is_new = self.pk is None
        if not self.slug:
            base_slug = slugify(self.name) or "board"
            slug = base_slug
            counter = 1
            while Board.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
        if is_new:
            # Create default columns
            default_columns = [
                "Backlog",
                "To Do",
                "In Progress",
                "Review/Testing",
                "Done",
            ]
            for i, name in enumerate(default_columns):
                self.lists.create(name=name, order=i)

    def can_user_view(self, user: User | AnonymousUser) -> bool:
        """Check if user has read-only or higher access to this board.

        An archived board is open only to board managers and its creator.
        """
        if not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        if self.created_by_id == user.id:
            return True
        if self.is_archived:
            from .permissions import user_can_manage_boards

            return user_can_manage_boards(user)
        if self.is_members_board and user.has_perm("aa_kanban.basic_access"):
            return True
        user_kanban_groups = KanbanGroup.objects.filter(
            models.Q(members=user) | models.Q(groups__in=user.groups.all())
        ).values_list("id", flat=True)
        user_group_ids = set(user_kanban_groups)
        write_group_ids = set(self.write_groups.values_list("id", flat=True))
        view_group_ids = set(self.view_groups.values_list("id", flat=True))
        return bool(user_group_ids & (write_group_ids | view_group_ids))

    def can_user_write(self, user: User | AnonymousUser) -> bool:
        """Check if user has write/mutation access to this board.

        An archived board is read-only for everyone.
        """
        if not user.is_authenticated or self.is_archived:
            return False
        return self._is_board_writer(user)

    def _is_board_writer(self, user: User) -> bool:
        """Superuser, board creator or member of a write group (archive ignored)."""
        if user.is_superuser or self.created_by_id == user.id:
            return True
        user_kanban_groups = KanbanGroup.objects.filter(
            models.Q(members=user) | models.Q(groups__in=user.groups.all())
        ).values_list("id", flat=True)
        user_group_ids = set(user_kanban_groups)
        write_group_ids = set(self.write_groups.values_list("id", flat=True))
        return bool(user_group_ids & write_group_ids)

    def can_user_see_all_cards(self, user: User | AnonymousUser) -> bool:
        """False when the board shows this user only their own cards."""
        if not self.own_cards_only:
            return True
        if not user.is_authenticated:
            return False
        if self._is_board_writer(user):
            return True
        from .permissions import user_can_manage_boards

        return user_can_manage_boards(user)

    def visible_cards(self, cards: "models.QuerySet[Card]", user: User):
        """Narrow a queryset of this board's cards to those the user may see."""
        if self.can_user_see_all_cards(user):
            return cards
        return cards.filter(pk__in=Card.objects.owned_by(user).values("pk"))

    def can_user_add_card(self, user: User | AnonymousUser, kanban_list) -> bool:
        """Writers add anywhere; own-cards readers only in the first column."""
        if self.can_user_write(user):
            return True
        if not self.own_cards_only or self.is_archived:
            return False
        if not self.can_user_view(user):
            return False
        first = self.lists.order_by("order", "id").first()
        return first is not None and first.pk == kanban_list.pk

    def get_stale_cards(self):
        """Return cards on this board that have been inactive longer than stale_card_alert_hours.

        Excludes cards in finished/completed columns (e.g. 'Done', 'Afgerond').
        Considers both card updates and comment timestamps for activity.
        Respects stale_card_repeat_hours for throttling:
          - If repeat_hours == 0: cards already alerted are excluded until new activity occurs.
          - If repeat_hours > 0: cards already alerted are excluded until repeat_hours have passed.
        """
        if (
            self.is_archived
            or not self.stale_card_alert_hours
            or self.stale_card_alert_hours <= 0
        ):
            return Card.objects.none()

        from datetime import timedelta

        from django.db.models import F, Max, Q
        from django.utils import timezone

        now = timezone.now()
        cutoff = now - timedelta(hours=self.stale_card_alert_hours)
        done_keywords = ["done", "afgerond", "completed", "closed", "gesloten"]
        done_q = Q()
        for kw in done_keywords:
            done_q |= Q(list__name__icontains=kw)

        qs = (
            Card.objects.filter(list__board=self)
            .exclude(done_q)
            .annotate(last_comment_time=Max("comments__created_at"))
            .filter(
                Q(last_comment_time__isnull=True, updated_at__lt=cutoff)
                | Q(
                    last_comment_time__isnull=False,
                    last_comment_time__lt=cutoff,
                    updated_at__lt=cutoff,
                )
            )
        )

        # Throttling / repeat check
        if self.stale_card_repeat_hours == 0:
            qs = qs.filter(
                Q(last_stale_alert_at__isnull=True)
                | Q(last_stale_alert_at__lt=F("updated_at"))
                | Q(
                    last_comment_time__isnull=False,
                    last_stale_alert_at__lt=F("last_comment_time"),
                )
            )
        else:
            repeat_cutoff = now - timedelta(hours=self.stale_card_repeat_hours)
            qs = qs.filter(
                Q(last_stale_alert_at__isnull=True)
                | Q(last_stale_alert_at__lt=repeat_cutoff)
                | Q(last_stale_alert_at__lt=F("updated_at"))
                | Q(
                    last_comment_time__isnull=False,
                    last_stale_alert_at__lt=F("last_comment_time"),
                )
            )

        return (
            qs.select_related("list", "created_by")
            .prefetch_related("assignees")
            .order_by("updated_at")
        )


class List(models.Model):
    """Column/List within a Kanban Board."""

    board = models.ForeignKey(
        Board,
        on_delete=models.CASCADE,
        related_name="lists",
    )
    name = models.CharField(max_length=100)
    description = models.TextField(
        blank=True, default="", help_text=_("Optional context for this column")
    )
    wip_limit = models.PositiveIntegerField(
        default=0, help_text=_("Maximum cards (0 for unlimited)")
    )
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("List")
        verbose_name_plural = _("Lists")
        ordering = ["order", "id"]

    def __str__(self) -> str:
        return f"{self.board.name} - {self.name}"


class Label(models.Model):
    """Global Color label for categorizing cards on boards."""

    name = models.CharField(max_length=50, unique=True)
    color = models.CharField(
        max_length=20,
        default="primary",
        help_text=(
            "Bootstrap badge color style "
            "(e.g. primary, success, danger, warning, info, dark)"
        ),
    )
    is_ticket_label = models.BooleanField(
        default=False,
        help_text="If True, this label can be selected by users when creating a ticket.",
    )

    class Meta:
        verbose_name = _("Label")
        verbose_name_plural = _("Labels")
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.color})"


class CardQuerySet(models.QuerySet):
    """Custom queryset for Card model."""

    def owned_by(self, user: User):
        """Cards the user created or is assigned to, directly or via a team."""
        return self.filter(
            models.Q(created_by=user)
            | models.Q(assignees=user)
            | models.Q(assigned_team__members=user)
            | models.Q(assigned_team__groups__in=user.groups.all())
        ).distinct()


class Card(models.Model):
    """Task card within a Kanban List."""

    COLOR_CHOICES = [
        ("", _("Default")),
        ("primary", _("Blue")),
        ("secondary", _("Grey")),
        ("success", _("Green")),
        ("danger", _("Red")),
        ("warning", _("Yellow")),
        ("info", _("Cyan")),
        ("light", _("Light")),
        ("dark", _("Dark")),
    ]

    list = models.ForeignKey(
        List,
        on_delete=models.CASCADE,
        related_name="cards",
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    color = models.CharField(
        max_length=20,
        choices=COLOR_CHOICES,
        default="",
        blank=True,
        help_text=_("Background color of the card"),
    )

    assignees = models.ManyToManyField(
        User,
        blank=True,
        related_name="assigned_kanban_cards",
    )
    labels = models.ManyToManyField(
        Label,
        blank=True,
        related_name="cards",
    )
    assigned_team = models.ForeignKey(
        "KanbanTeam",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tickets",
        help_text=_("Target team for this ticket"),
    )
    discord_thread_id = models.BigIntegerField(
        null=True,
        blank=True,
        help_text=_("ID of the associated Discord Thread"),
    )

    due_date = models.DateTimeField(null=True, blank=True)
    last_stale_alert_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text=_("Timestamp when the last stale card alert was sent for this card."),
    )
    moved_to_list_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text=_("When the card most recently entered its current list."),
    )
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CardQuerySet.as_manager()

    class Meta:
        verbose_name = _("Card")
        verbose_name_plural = _("Cards")
        ordering = ["order", "id"]

    def __str__(self) -> str:
        return self.title

    def is_owned_by(self, user: User | AnonymousUser) -> bool:
        """True when the user created the card or is assigned to it."""
        if not user.is_authenticated:
            return False
        return Card.objects.owned_by(user).filter(pk=self.pk).exists()

    def can_user_view(self, user: User | AnonymousUser) -> bool:
        board = self.list.board
        if not board.can_user_view(user):
            return False
        return board.can_user_see_all_cards(user) or self.is_owned_by(user)

    def can_user_edit(self, user: User | AnonymousUser) -> bool:
        """Title, description and comments: writers, or owners on own-cards boards."""
        board = self.list.board
        if board.can_user_write(user):
            return True
        return (
            board.own_cards_only
            and not board.is_archived
            and board.can_user_view(user)
            and self.is_owned_by(user)
        )


class Comment(models.Model):
    """Comment on a Kanban Card."""

    card = models.ForeignKey(
        Card,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="kanban_comments",
        null=True,
        blank=True,
        help_text=_(
            "Null when posted by a Discord user with no linked Alliance Auth account."
        ),
    )
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Comment")
        verbose_name_plural = _("Comments")
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"Comment by {self.author} on {self.card.title}"


class KanbanAttachment(models.Model):
    """Uploaded image or file attachment for cards and tickets."""

    uploader = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="kanban_attachments",
    )
    file = models.FileField(
        upload_to="aa_kanban/uploads/%Y/%m/",
        help_text=_("Uploaded image or attachment file"),
    )
    original_filename = models.CharField(max_length=255)
    size = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Kanban Attachment")
        verbose_name_plural = _("Kanban Attachments")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.original_filename} ({self.size} bytes)"


class IntakeApiKey(models.Model):
    """API key for the Discord thread router (intake endpoint).

    Only the SHA-256 hash is stored; the key itself is shown once, when it is made.
    """

    name = models.CharField(max_length=100, help_text=_("Who or what uses this key."))
    key_hash = models.CharField(max_length=64, unique=True, editable=False)
    prefix = models.CharField(
        max_length=8,
        editable=False,
        help_text=_("First characters of the key, to recognise it."),
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("Intake API key")
        verbose_name_plural = _("Intake API keys")
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.prefix}…)"

    @staticmethod
    def hash_key(raw_key: str) -> str:
        import hashlib

        return hashlib.sha256(raw_key.encode()).hexdigest()

    def set_new_key(self) -> str:
        """Give this record a fresh key; returns the key, which is not stored."""
        import secrets

        raw_key = secrets.token_urlsafe(32)
        self.key_hash = self.hash_key(raw_key)
        self.prefix = raw_key[:8]
        return raw_key

    @classmethod
    def lookup(cls, raw_key: str) -> "IntakeApiKey | None":
        if not raw_key:
            return None
        return cls.objects.filter(
            key_hash=cls.hash_key(raw_key), is_active=True
        ).first()


class GroupTicketRule(models.Model):
    """Open a ticket for a team when someone joins or leaves an Auth group.

    Used for things Auth cannot do itself, such as giving or taking away an
    in-game corporation role (ESI cannot change roles).
    """

    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name="kanban_ticket_rules",
        help_text=_("Auth group to watch."),
    )
    team = models.ForeignKey(
        KanbanTeam,
        on_delete=models.CASCADE,
        related_name="group_ticket_rules",
        help_text=_("Team that gets the ticket, on its ticket board."),
    )
    on_join = models.BooleanField(
        default=True, help_text=_("Open a ticket when someone joins the group.")
    )
    on_leave = models.BooleanField(
        default=True, help_text=_("Open a ticket when someone leaves the group.")
    )
    action = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text=_("What to do in-game, e.g. 'Factory Manager role'."),
    )
    enabled = models.BooleanField(default=True)

    class Meta:
        verbose_name = _("Group ticket rule")
        verbose_name_plural = _("Group ticket rules")
        ordering = ["group__name", "team__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["group", "team"], name="unique_group_ticket_rule"
            )
        ]

    def __str__(self) -> str:
        return f"{self.group.name} -> {self.team.name}"
