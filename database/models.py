from __future__ import annotations

import datetime
from enum import StrEnum
from typing import List, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Guild(Base):
    __tablename__ = "guilds"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    archive_category_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    panels: Mapped[List["TicketPanel"]] = relationship(back_populates="guild", cascade="all, delete-orphan")
    forms: Mapped[List["TicketForm"]] = relationship(back_populates="guild", cascade="all, delete-orphan")
    statuses: Mapped[List["TicketStatus"]] = relationship(back_populates="guild", cascade="all, delete-orphan")
    tickets: Mapped[List["Ticket"]] = relationship(back_populates="guild", cascade="all, delete-orphan")
    staff_roles: Mapped[List["StaffRole"]] = relationship(back_populates="guild", cascade="all, delete-orphan")
    audit_logs: Mapped[List["AuditLog"]] = relationship(back_populates="guild", cascade="all, delete-orphan")
    user_points: Mapped[List["UserPoints"]] = relationship(back_populates="guild", cascade="all, delete-orphan")
    foxhole_localizations: Mapped[List["FoxholeItemLocalization"]] = relationship(
        back_populates="guild", cascade="all, delete-orphan"
    )
    foxhole_recipe_overrides: Mapped[List["FoxholeRecipeOverride"]] = relationship(
        back_populates="guild", cascade="all, delete-orphan"
    )
    unknown_item_queries: Mapped[List["UnknownItemQuery"]] = relationship(
        back_populates="guild", cascade="all, delete-orphan"
    )
    notification_settings: Mapped[Optional["NotificationSettings"]] = relationship(
        back_populates="guild", cascade="all, delete-orphan", uselist=False
    )
    log_settings: Mapped[Optional["LogSettings"]] = relationship(
        back_populates="guild", cascade="all, delete-orphan", uselist=False
    )
    role_panels: Mapped[List["RolePanel"]] = relationship(
        back_populates="guild", cascade="all, delete-orphan"
    )
    recruitment_settings: Mapped[List["RecruitmentSettings"]] = relationship(
        back_populates="guild", cascade="all, delete-orphan"
    )
    recruitment_applications: Mapped[List["RecruitmentApplication"]] = relationship(
        back_populates="guild", cascade="all, delete-orphan"
    )


class TicketPanel(Base):
    __tablename__ = "ticket_panels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"))
    panel_channel_id: Mapped[int] = mapped_column(BigInteger)
    panel_message_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    color: Mapped[int] = mapped_column(Integer, default=0x5865F2)
    category_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    form_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("ticket_forms.id", ondelete="SET NULL"), nullable=True
    )
    ping_role_ids: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    viewer_role_ids: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    button_label: Mapped[str] = mapped_column(String(80), default="Создать заявку")
    button_emoji: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    guild: Mapped["Guild"] = relationship(back_populates="panels")
    form: Mapped[Optional["TicketForm"]] = relationship(back_populates="panels")
    tickets: Mapped[List["Ticket"]] = relationship(back_populates="panel", cascade="all, delete-orphan")
    staff_roles: Mapped[List["StaffRole"]] = relationship(back_populates="panel", cascade="all, delete-orphan")


class TicketForm(Base):
    __tablename__ = "ticket_forms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    guild: Mapped["Guild"] = relationship(back_populates="forms")
    fields: Mapped[List["FormField"]] = relationship(
        back_populates="form", cascade="all, delete-orphan", order_by="FormField.order"
    )
    panels: Mapped[List["TicketPanel"]] = relationship(back_populates="form")
    tickets: Mapped[List["Ticket"]] = relationship(back_populates="form")


class FormField(Base):
    __tablename__ = "form_fields"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    form_id: Mapped[int] = mapped_column(Integer, ForeignKey("ticket_forms.id", ondelete="CASCADE"))
    label: Mapped[str] = mapped_column(String(45))
    placeholder: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    field_type: Mapped[str] = mapped_column(String(50), default="text")
    options: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True)
    min_length: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    max_length: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    form: Mapped["TicketForm"] = relationship(back_populates="fields")
    responses: Mapped[List["TicketResponse"]] = relationship(back_populates="field")


class TicketStatus(Base):
    __tablename__ = "ticket_statuses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(50))
    color: Mapped[int] = mapped_column(Integer, default=0x5865F2)
    emoji: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    order: Mapped[int] = mapped_column(Integer, default=0)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    is_closed: Mapped[bool] = mapped_column(Boolean, default=False)

    guild: Mapped["Guild"] = relationship(back_populates="statuses")
    tickets: Mapped[List["Ticket"]] = relationship(back_populates="status")


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"))
    panel_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("ticket_panels.id", ondelete="SET NULL"), nullable=True
    )
    form_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("ticket_forms.id", ondelete="SET NULL"), nullable=True
    )
    status_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("ticket_statuses.id", ondelete="SET NULL"), nullable=True
    )
    ticket_channel_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    original_category_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    ticket_message_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    author_id: Mapped[int] = mapped_column(BigInteger)
    assignee_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    number: Mapped[int] = mapped_column(Integer)
    is_closed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
    closed_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, nullable=True)
    closed_by: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)

    __table_args__ = (UniqueConstraint("guild_id", "number", name="uq_ticket_number"),)

    guild: Mapped["Guild"] = relationship(back_populates="tickets")
    panel: Mapped[Optional["TicketPanel"]] = relationship(back_populates="tickets")
    form: Mapped[Optional["TicketForm"]] = relationship(back_populates="tickets")
    status: Mapped[Optional["TicketStatus"]] = relationship(back_populates="tickets")
    responses: Mapped[List["TicketResponse"]] = relationship(
        back_populates="ticket", cascade="all, delete-orphan"
    )
    assignees: Mapped[List["TicketAssignee"]] = relationship(
        back_populates="ticket", cascade="all, delete-orphan"
    )
    reports: Mapped[List["TicketReport"]] = relationship(
        back_populates="ticket", cascade="all, delete-orphan", order_by="TicketReport.created_at"
    )
    order_items: Mapped[List["TicketOrderItem"]] = relationship(
        back_populates="ticket", cascade="all, delete-orphan", order_by="TicketOrderItem.position"
    )


class TicketResponse(Base):
    __tablename__ = "ticket_responses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(Integer, ForeignKey("tickets.id", ondelete="CASCADE"))
    field_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("form_fields.id", ondelete="SET NULL"), nullable=True
    )
    field_label: Mapped[str] = mapped_column(String(100))
    field_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    value: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())

    ticket: Mapped["Ticket"] = relationship(back_populates="responses")
    field: Mapped[Optional["FormField"]] = relationship(back_populates="responses")


class StaffRole(Base):
    __tablename__ = "staff_roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"))
    role_id: Mapped[int] = mapped_column(BigInteger)
    role_type: Mapped[str] = mapped_column(String(20))  # admin, moderator, operator
    panel_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("ticket_panels.id", ondelete="CASCADE"), nullable=True
    )

    guild: Mapped["Guild"] = relationship(back_populates="staff_roles")
    panel: Mapped[Optional["TicketPanel"]] = relationship(back_populates="staff_roles")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(BigInteger)
    user_name: Mapped[str] = mapped_column(String(100))
    action: Mapped[str] = mapped_column(String(100))
    target_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    target_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    details: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())

    guild: Mapped["Guild"] = relationship(back_populates="audit_logs")


class NotificationSettings(Base):
    __tablename__ = "notification_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"), unique=True)
    notify_new_ticket: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_status_change: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_assignment: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_close: Mapped[bool] = mapped_column(Boolean, default=True)
    dm_author_on_close: Mapped[bool] = mapped_column(Boolean, default=False)

    guild: Mapped["Guild"] = relationship(back_populates="notification_settings")


class LogSettings(Base):
    __tablename__ = "log_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"), unique=True)
    channel_create: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    channel_close: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    channel_error: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    channel_admin: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)

    guild: Mapped["Guild"] = relationship(back_populates="log_settings")


class RolePanel(Base):
    __tablename__ = "role_panels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"), index=True
    )
    panel_channel_id: Mapped[int] = mapped_column(BigInteger)
    panel_message_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    color: Mapped[int] = mapped_column(Integer, default=0x5865F2)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    guild: Mapped["Guild"] = relationship(back_populates="role_panels")
    items: Mapped[List["RolePanelItem"]] = relationship(
        back_populates="panel",
        cascade="all, delete-orphan",
        order_by="RolePanelItem.position",
    )


class RolePanelItem(Base):
    __tablename__ = "role_panel_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    panel_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("role_panels.id", ondelete="CASCADE"), index=True
    )
    role_id: Mapped[int] = mapped_column(BigInteger)
    label: Mapped[str] = mapped_column(String(80))
    emoji: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    rules: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    panel: Mapped["RolePanel"] = relationship(back_populates="items")

    __table_args__ = (UniqueConstraint("panel_id", "role_id", name="uq_role_panel_role"),)


class ApplicationKind(StrEnum):
    MEMBERSHIP = "MEMBERSHIP"
    ALLIANCE = "ALLIANCE"
    AIRCRAFT = "AIRCRAFT"


class RecruitmentSettings(Base):
    __tablename__ = "recruitment_settings"
    __table_args__ = (UniqueConstraint("guild_id", "kind", name="uq_recruitment_guild_kind"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("guilds.id", ondelete="CASCADE")
    )
    kind: Mapped[str] = mapped_column(String(20), server_default=ApplicationKind.MEMBERSHIP)
    applicant_role_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    panel_channel_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    panel_message_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    ticket_category_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    archive_channel_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    accepted_role_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    panel_title: Mapped[str] = mapped_column(String(100), default="Вступление в клан")
    panel_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    button_label: Mapped[str] = mapped_column(String(80), default="Подать заявку")
    button_emoji: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    channel_name_template: Mapped[str] = mapped_column(
        String(100), default="recruit-{application_id}"
    )
    allow_multiple_active: Mapped[bool] = mapped_column(Boolean, default=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    guild: Mapped["Guild"] = relationship(back_populates="recruitment_settings")
    questions: Mapped[List["RecruitmentQuestion"]] = relationship(
        back_populates="settings",
        cascade="all, delete-orphan",
        order_by="RecruitmentQuestion.position",
    )
    staff_roles: Mapped[List["RecruitmentStaffRole"]] = relationship(
        back_populates="settings", cascade="all, delete-orphan"
    )


class RecruitmentQuestion(Base):
    __tablename__ = "recruitment_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    settings_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("recruitment_settings.id", ondelete="CASCADE"), index=True
    )
    label: Mapped[str] = mapped_column(String(45))
    placeholder: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    input_style: Mapped[str] = mapped_column(String(20), default="short")
    required: Mapped[bool] = mapped_column(Boolean, default=True)
    min_length: Mapped[int] = mapped_column(Integer, default=0)
    max_length: Mapped[int] = mapped_column(Integer, default=1024)
    position: Mapped[int] = mapped_column(Integer, default=0)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    settings: Mapped["RecruitmentSettings"] = relationship(back_populates="questions")


class RecruitmentStaffRole(Base):
    __tablename__ = "recruitment_staff_roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    settings_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("recruitment_settings.id", ondelete="CASCADE"), index=True
    )
    role_id: Mapped[int] = mapped_column(BigInteger)

    settings: Mapped["RecruitmentSettings"] = relationship(back_populates="staff_roles")

    __table_args__ = (
        UniqueConstraint("settings_id", "role_id", name="uq_recruitment_staff_role"),
    )


class RecruitmentApplication(Base):
    __tablename__ = "recruitment_applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    kind: Mapped[str] = mapped_column(String(20), server_default=ApplicationKind.MEMBERSHIP)
    ticket_channel_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, nullable=True, unique=True
    )
    ticket_message_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="PENDING", index=True)
    reviewer_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    answers: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
    reviewed_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, nullable=True)
    closed_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, nullable=True)
    closed_by: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    archive_message_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)

    guild: Mapped["Guild"] = relationship(back_populates="recruitment_applications")

class TicketAssignee(Base):
    __tablename__ = "ticket_assignees"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(Integer, ForeignKey("tickets.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(BigInteger)
    assigned_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
    assigned_by: Mapped[int] = mapped_column(BigInteger)

    ticket: Mapped["Ticket"] = relationship(back_populates="assignees")

    __table_args__ = (UniqueConstraint("ticket_id", "user_id", name="uq_ticket_assignee"),)


class TicketReport(Base):
    __tablename__ = "ticket_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(Integer, ForeignKey("tickets.id", ondelete="CASCADE"))
    author_id: Mapped[int] = mapped_column(BigInteger)
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())

    ticket: Mapped["Ticket"] = relationship(back_populates="reports")


class UserPoints(Base):
    __tablename__ = "user_points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(BigInteger)
    points: Mapped[int] = mapped_column(Integer, default=0)
    total_earned: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    guild: Mapped["Guild"] = relationship(back_populates="user_points")

    __table_args__ = (UniqueConstraint("guild_id", "user_id", name="uq_user_points"),)


class FoxholeItem(Base):
    __tablename__ = "foxhole_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    api_id: Mapped[str] = mapped_column(String(200), unique=True)
    api_name: Mapped[str] = mapped_column(String(200), index=True)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    faction: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    is_vehicle: Mapped[bool] = mapped_column(Boolean, default=False)
    production_group: Mapped[str] = mapped_column(String(20), default="item")
    crate_size: Mapped[int] = mapped_column(Integer, default=1)
    amount_produced: Mapped[int] = mapped_column(Integer, default=1)
    vehicle_crate_size: Mapped[int] = mapped_column(Integer, default=3)
    factory_site: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    factory_cost: Mapped[dict] = mapped_column(JSON, default=dict)
    mpf_available: Mapped[bool] = mapped_column(Boolean, default=False)
    mpf_max_crates: Mapped[int] = mapped_column(Integer, default=9)
    source: Mapped[str] = mapped_column(String(50), default="bundled")
    source_version: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    source_updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, nullable=True)
    dataset_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    upstream_fingerprint: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    synced_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())

    localizations: Mapped[List["FoxholeItemLocalization"]] = relationship(
        back_populates="item", cascade="all, delete-orphan"
    )
    production_recipes: Mapped[List["FoxholeProductionRecipe"]] = relationship(
        back_populates="item", cascade="all, delete-orphan"
    )


class FoxholeItemLocalization(Base):
    __tablename__ = "foxhole_item_localizations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"))
    item_id: Mapped[int] = mapped_column(Integer, ForeignKey("foxhole_items.id", ondelete="CASCADE"))
    ru_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    translation_status: Mapped[str] = mapped_column(String(20), default="missing")
    is_vehicle_override: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    production_group_override: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    overrides: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    guild: Mapped["Guild"] = relationship(back_populates="foxhole_localizations")
    item: Mapped["FoxholeItem"] = relationship(back_populates="localizations")
    aliases: Mapped[List["FoxholeItemAlias"]] = relationship(
        back_populates="localization", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("guild_id", "item_id", name="uq_foxhole_localization"),
    )


class FoxholeItemAlias(Base):
    __tablename__ = "foxhole_item_aliases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    localization_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("foxhole_item_localizations.id", ondelete="CASCADE")
    )
    alias: Mapped[str] = mapped_column(String(200))
    normalized_alias: Mapped[str] = mapped_column(String(200), index=True)
    alias_type: Mapped[str] = mapped_column(String(30), default="custom")
    priority: Mapped[int] = mapped_column(Integer, default=100)
    created_by: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())

    localization: Mapped["FoxholeItemLocalization"] = relationship(back_populates="aliases")

    __table_args__ = (
        UniqueConstraint("localization_id", "normalized_alias", name="uq_foxhole_alias"),
    )


class FoxholeResource(Base):
    __tablename__ = "foxhole_resources"

    resource_key: Mapped[str] = mapped_column(String(30), primary_key=True)
    api_name: Mapped[str] = mapped_column(String(100))
    crate_size: Mapped[int] = mapped_column(Integer)
    source: Mapped[str] = mapped_column(String(50), default="foxholehq")
    source_version: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    synced_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())


class FoxholeSeedState(Base):
    __tablename__ = "foxhole_seed_states"

    guild_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"), primary_key=True
    )
    seed_version: Mapped[int] = mapped_column(Integer, default=0)
    applied_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())


class UnknownItemQuery(Base):
    __tablename__ = "unknown_item_queries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("guilds.id", ondelete="CASCADE")
    )
    raw_query: Mapped[str] = mapped_column(String(300))
    normalized_query: Mapped[str] = mapped_column(String(300), index=True)
    count: Mapped[int] = mapped_column(Integer, default=1)
    last_seen_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())

    guild: Mapped["Guild"] = relationship(back_populates="unknown_item_queries")

    __table_args__ = (
        UniqueConstraint("guild_id", "normalized_query", name="uq_unknown_item_query"),
    )


class FoxholeProductionRecipe(Base):
    __tablename__ = "foxhole_production_recipes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("foxhole_items.id", ondelete="CASCADE")
    )
    production_method: Mapped[str] = mapped_column(String(50))
    output_quantity: Mapped[int] = mapped_column(Integer, default=1)
    output_unit: Mapped[str] = mapped_column(String(20), default="crate")
    materials: Mapped[dict] = mapped_column(JSON, default=dict)
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    building: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    recipe_kind: Mapped[str] = mapped_column(String(30), default="standard")
    source: Mapped[str] = mapped_column(String(50), default="foxholehq")
    source_version: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    item: Mapped["FoxholeItem"] = relationship(back_populates="production_recipes")

    __table_args__ = (
        UniqueConstraint("item_id", "production_method", name="uq_foxhole_recipe_method"),
    )


class FoxholeRecipeOverride(Base):
    __tablename__ = "foxhole_recipe_overrides"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("guilds.id", ondelete="CASCADE"), index=True
    )
    item_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("foxhole_items.id", ondelete="CASCADE"), index=True
    )
    production_method: Mapped[str] = mapped_column(String(50))
    building: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    materials: Mapped[dict] = mapped_column(JSON, default=dict)
    output_quantity: Mapped[int] = mapped_column(Integer, default=1)
    output_unit: Mapped[str] = mapped_column(String(20), default="item")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    guild: Mapped["Guild"] = relationship(back_populates="foxhole_recipe_overrides")
    item: Mapped["FoxholeItem"] = relationship()

    __table_args__ = (
        UniqueConstraint(
            "guild_id", "item_id", "production_method",
            name="uq_foxhole_recipe_override",
        ),
    )


class FoxholeSyncState(Base):
    __tablename__ = "foxhole_sync_states"

    source: Mapped[str] = mapped_column(String(50), primary_key=True)
    source_version: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    source_updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, nullable=True)
    dataset_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    last_attempt_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, nullable=True)
    last_success_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, nullable=True)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    item_count: Mapped[int] = mapped_column(Integer, default=0)
    recipe_count: Mapped[int] = mapped_column(Integer, default=0)


class TicketOrderItem(Base):
    __tablename__ = "ticket_order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(Integer, ForeignKey("tickets.id", ondelete="CASCADE"))
    item_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("foxhole_items.id", ondelete="SET NULL"), nullable=True
    )
    position: Mapped[int] = mapped_column(Integer, default=0)
    quantity: Mapped[int] = mapped_column(Integer)
    unit: Mapped[str] = mapped_column(String(20))
    query: Mapped[str] = mapped_column(String(300))
    display_name: Mapped[str] = mapped_column(String(200))
    confidence: Mapped[int] = mapped_column(Integer)
    matched_by: Mapped[str] = mapped_column(String(50))
    cost_snapshot: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    ticket: Mapped["Ticket"] = relationship(back_populates="order_items")
    item: Mapped[Optional["FoxholeItem"]] = relationship()
