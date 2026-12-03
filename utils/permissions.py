from __future__ import annotations

from typing import Optional

import discord
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import (
    ApplicationKind,
    RecruitmentApplication,
    RecruitmentSettings,
    RecruitmentStaffRole,
    StaffRole,
)


class PermissionChecker:

    @staticmethod
    def is_discord_admin(interaction: discord.Interaction) -> bool:
        """Return whether the member has Discord's Administrator permission."""
        return bool(interaction.user.guild_permissions.administrator)

    @staticmethod
    def is_ticket_author_or_discord_admin(
        interaction: discord.Interaction,
        ticket,
    ) -> bool:
        if (
            ticket.guild_id != interaction.guild_id
            or ticket.ticket_channel_id != interaction.channel_id
        ):
            return False
        return (
            interaction.user.id == ticket.author_id
            or PermissionChecker.is_discord_admin(interaction)
        )

    @staticmethod
    async def is_bot_admin(
        interaction: discord.Interaction,
        session: AsyncSession,
    ) -> bool:
        if interaction.user.guild_permissions.administrator:
            return True
        result = await session.execute(
            select(StaffRole).where(
                StaffRole.guild_id == interaction.guild_id,
                StaffRole.role_type == "admin",
                StaffRole.panel_id.is_(None),
            )
        )
        admin_roles = result.scalars().all()
        user_role_ids = {r.id for r in interaction.user.roles}
        return any(sr.role_id in user_role_ids for sr in admin_roles)

    @staticmethod
    async def is_staff(
        interaction: discord.Interaction,
        session: AsyncSession,
        panel_id: Optional[int] = None,
    ) -> bool:
        if interaction.user.guild_permissions.administrator:
            return True

        query = select(StaffRole).where(
            StaffRole.guild_id == interaction.guild_id,
        )
        result = await session.execute(query)
        all_roles = result.scalars().all()

        user_role_ids = {r.id for r in interaction.user.roles}

        for sr in all_roles:
            if sr.role_id not in user_role_ids:
                continue
            if sr.panel_id is None:
                return True
            if panel_id is not None and sr.panel_id == panel_id:
                return True

        return False

    @staticmethod
    async def can_manage_ticket(
        interaction: discord.Interaction,
        session: AsyncSession,
        ticket,
    ) -> bool:
        if interaction.user.id == ticket.author_id:
            return True
        return await PermissionChecker.is_staff(interaction, session, ticket.panel_id)

    @staticmethod
    async def is_recruitment_staff(
        interaction: discord.Interaction,
        session: AsyncSession,
        application: RecruitmentApplication | None,
    ) -> bool:
        """Centralized recruitment permission check for every management action."""
        if (
            application is None or application.guild_id != interaction.guild_id
            or application.ticket_channel_id != interaction.channel_id
            or not isinstance(interaction.user, discord.Member)
        ):
            return False
        if application.kind == ApplicationKind.MEMBERSHIP and interaction.user.guild_permissions.administrator:
            return True
        settings_id = await session.scalar(
            select(RecruitmentSettings.id).where(
                RecruitmentSettings.guild_id == interaction.guild_id,
                RecruitmentSettings.kind == application.kind,
            )
        )
        if settings_id is None:
            return False
        result = await session.execute(
            select(RecruitmentStaffRole.role_id).where(
                RecruitmentStaffRole.settings_id == settings_id
            )
        )
        allowed_role_ids = set(result.scalars().all())
        return any(role.id != interaction.guild_id and role.id in allowed_role_ids for role in interaction.user.roles)
