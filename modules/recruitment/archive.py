"""Recruitment audit export and private channel archival."""
from __future__ import annotations

import asyncio
import datetime
import io
import logging

import discord
from sqlalchemy import select

from database.models import (
    ApplicationKind,
    AuditLog,
    Guild,
    RecruitmentApplication,
    RecruitmentSettings,
    StaffRole,
)
from database.session import async_session_maker
from services.audit_service import AuditService
from utils.recruitment_transcript import archive_files, collect_messages

logger = logging.getLogger(__name__)
TOPIC = "Hector recruitment audit — закрытый журнал заявок на вступление"
ARCHIVE_CHANNELS = {
    ApplicationKind.MEMBERSHIP: ("hector-recruitment-archive", TOPIC),
    ApplicationKind.ALLIANCE: ("hector-alliance-archive", "Hector · закрытый журнал заявок на союзника"),
    ApplicationKind.AIRCRAFT: ("hector-aircraft-archive", "Hector · закрытый журнал заказов самолётов"),
}


async def ensure_destination(guild, kind=ApplicationKind.MEMBERSHIP):
    name, topic = ARCHIVE_CHANNELS[kind]
    async with async_session_maker() as session:
        db_guild = await session.get(Guild, guild.id, with_for_update=True)
        settings = await session.scalar(select(RecruitmentSettings).where(
            RecruitmentSettings.guild_id == guild.id, RecruitmentSettings.kind == kind,
        ))
        if not db_guild or not settings:
            raise ValueError("Настройки заявок не найдены.")
        permissions = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True,
                read_message_history=True, attach_files=True, embed_links=True, manage_channels=True),
        }
        roles = await session.scalars(select(StaffRole).where(StaffRole.guild_id == guild.id, StaffRole.role_type == "admin"))
        for row in roles:
            role = guild.get_role(row.role_id)
            if role and not role.is_default():
                permissions[role] = discord.PermissionOverwrite(view_channel=True, read_message_history=True, send_messages=False)
        category = guild.get_channel(db_guild.archive_category_id) if db_guild.archive_category_id else None
        if not isinstance(category, discord.CategoryChannel) or len(category.channels) >= 49:
            category = await guild.create_category("Архив заявок · Hector", overwrites=permissions)
            db_guild.archive_category_id = category.id
        else:
            await category.edit(overwrites=permissions, reason="Private recruitment archive")
        channel = guild.get_channel(settings.archive_channel_id) if settings.archive_channel_id else None
        if not isinstance(channel, discord.TextChannel):
            channel = next((c for c in guild.text_channels if c.topic == topic and c.name == name), None)
        if channel is None:
            channel = await guild.create_text_channel(name, category=category, overwrites=permissions, topic=topic)
        else:
            await channel.edit(overwrites=permissions, reason="Private recruitment audit log")
        settings.archive_channel_id = channel.id
        await session.commit()
        return channel, category, permissions


async def archive_application(guild, application_id: int, actor_id: int | None = None):
    from modules.recruitment.service import APPLICATION_TITLES, RecruitmentError

    async with async_session_maker() as session:
        application = await session.get(RecruitmentApplication, application_id, with_for_update=True)
        if not application or application.guild_id != guild.id:
            raise RecruitmentError("Заявка не найдена.")
        if application.status == "PENDING":
            raise RecruitmentError("Сначала примите или отклоните заявку.")
        channel = guild.get_channel(application.ticket_channel_id)
        if not isinstance(channel, discord.TextChannel):
            raise RecruitmentError("Исходный канал не найден; переписка не архивирована.")
        log_channel, category, permissions = await ensure_destination(guild, application.kind)
        if application.archive_message_id:
            try:
                await log_channel.fetch_message(application.archive_message_id)
            except discord.NotFound:
                application.archive_message_id = None
            else:
                await channel.edit(category=category, overwrites=permissions, sync_permissions=False)
                return application
        old_category, old_permissions, old_name = channel.category, channel.overwrites, channel.name
        try:
            # Freeze the source before exporting, so no recruit/staff messages fall outside the snapshot.
            await channel.edit(category=category, overwrites=permissions, sync_permissions=False,
                name=f"closed-{channel.name}"[:100] if not channel.name.startswith("closed-") else channel.name,
                reason="Archive recruitment application")
            closed_at = application.closed_at or datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
            closer = application.closed_by
            if application.closed_at and closer is None:
                previous = await session.scalar(select(AuditLog).where(AuditLog.guild_id == guild.id,
                    AuditLog.target_type == "RECRUITMENT_APPLICATION", AuditLog.target_id == application.id,
                    AuditLog.action == "RECRUITMENT_CLOSED").order_by(AuditLog.id.desc()).limit(1))
                closer = previous.user_id if previous else None
            elif closer is None:
                closer = actor_id
            def who(user_id):
                member = guild.get_member(user_id) if user_id else None
                return f"{member.display_name if member else 'Пользователь'} ({user_id})" if user_id else "Не зафиксировано"
            status = "Принят" if application.status == "ACCEPTED" else "Отклонён"
            title = f"{APPLICATION_TITLES[application.kind]} №{application.id} · {status}"
            summary = [f"Автор: {who(application.user_id)}", f"Решение принял: {who(application.reviewer_id)}",
                f"Закрыл: {who(closer)}", f"Создана: {application.created_at} UTC",
                f"Решение: {application.reviewed_at} UTC", f"Закрыта: {closed_at} UTC",
                f"Причина отказа: {application.rejection_reason or '—'}", "Анкета:"]
            summary += [f"{a.get('label', a.get('field_label', 'Вопрос'))}: {a.get('value', a.get('answer', ''))}" for a in application.answers]
            records = await collect_messages(channel)
            bundle, preview, pages = await asyncio.to_thread(archive_files, title, summary, records)
            if max(len(bundle), len(preview)) > guild.filesize_limit:
                raise RecruitmentError("Архив превышает лимит файла Discord. Заявка не закрыта, канал сохранён.")
            marker = f"hector-recruitment-archive:{application.id}"
            receipt = None
            async for message in log_channel.history(limit=None, after=application.created_at.replace(tzinfo=datetime.UTC)):
                if message.author.id == guild.me.id and any(e.footer.text == marker for e in message.embeds):
                    receipt = message
                    break
            embed = discord.Embed(title=title, color=0xB8D887,
                description=f"Автор: <@{application.user_id}>\nРешение принял: <@{application.reviewer_id}>\n"
                    f"Закрыл: {f'<@{closer}>' if closer else 'не зафиксировано'}\n"
                    f"Создана: {application.created_at} UTC\nЗакрыта: {closed_at} UTC\n"
                    f"[Оригинальная переписка]({channel.jump_url})\n"
                    f"Сообщений: {len(records)} · PNG-страниц: {pages}\n"
                    "ZIP содержит все PNG-снимки и полный HTML-транскрипт. Вложения сохранены в исходном канале.")
            if application.rejection_reason:
                embed.add_field(name="Причина отказа", value=application.rejection_reason[:1024], inline=False)
            embed.set_footer(text=marker)
            embed.set_image(url="attachment://preview.png")
            files = [discord.File(io.BytesIO(bundle), filename=f"recruitment-{application.id}.zip"),
                     discord.File(io.BytesIO(preview), filename="preview.png")]
            if receipt:
                await receipt.edit(embed=embed, attachments=files, allowed_mentions=discord.AllowedMentions.none())
            else:
                receipt = await log_channel.send(embed=embed, files=files, allowed_mentions=discord.AllowedMentions.none())
            application.archive_message_id = receipt.id
            application.closed_at = closed_at
            application.closed_by = closer
            await AuditService.log(session, guild_id=guild.id, user_id=closer or guild.me.id,
                user_name=who(closer), action="RECRUITMENT_CLOSED" if actor_id else "RECRUITMENT_ARCHIVED",
                target_type="RECRUITMENT_APPLICATION", target_id=application.id,
                details={"archive_channel_id": log_channel.id, "archive_message_id": receipt.id,
                         "messages": len(records), "png_pages": pages})
            await session.commit()
            return application
        except Exception:
            try:
                await channel.edit(category=old_category, overwrites=old_permissions, name=old_name, sync_permissions=False,
                    reason="Recruitment archive failed; restore source channel")
            except discord.HTTPException:
                logger.exception("Could not restore recruitment channel %s", channel.id)
            raise
