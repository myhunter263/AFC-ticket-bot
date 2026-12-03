import asyncio
import datetime
import io
import os
import time
import zipfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import discord
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from database.models import (
    AuditLog,
    Guild,
    RecruitmentApplication,
    RecruitmentSettings,
    StaffRole,
)
from modules.recruitment import archive
from modules.recruitment.service import RecruitmentError
from utils.recruitment_transcript import archive_files, collect_messages

real_ensure_destination = archive.ensure_destination


def test_export_paginates_and_escapes_all_text():
    records = [{"heading": "Игрок <script>alert(1)</script>", "body": "Переписка\n" * 130}]
    bundle, preview, pages = archive_files("Заявка №1", ["Ответ: строка 1\nстрока 2"], records)
    with zipfile.ZipFile(io.BytesIO(bundle)) as z:
        text = z.read("transcript.html").decode("utf-8")
        assert "<script>" not in text
        assert "&lt;script&gt;" in text
        assert text.count("Переписка") == 130
        assert pages >= 3
        assert len([n for n in z.namelist() if n.endswith(".png")]) == pages
        assert preview == z.read("conversation-0001.png")


@pytest.mark.asyncio
async def test_history_is_not_limited_to_500_and_includes_embeds_attachments():
    calls = []
    async def history(**kwargs):
        calls.append(kwargs)
        for i in range(501):
            yield SimpleNamespace(id=i, clean_content="Текст", reference=None, reactions=[], stickers=[],
                created_at=datetime.datetime.now(datetime.UTC), edited_at=None, jump_url=f"https://discord.com/channels/1/2/{i}",
                author=SimpleNamespace(id=3, display_name="Автор"),
                embeds=[discord.Embed(title="Анкета", description="Описание").add_field(name="Опыт", value="5 лет")],
                attachments=[SimpleNamespace(filename="file.png", size=10, url="https://cdn.discordapp.com/test")])
    result = await collect_messages(SimpleNamespace(history=history))
    assert len(result) == 501
    assert calls == [{"limit": None, "oldest_first": True}]
    assert "Опыт: 5 лет" in result[-1]["body"]
    assert "file.png" in result[-1]["body"]


@pytest_asyncio.fixture
async def scenario(monkeypatch):
    url = os.getenv("CRM_TEST_DATABASE_URL")
    if not url:
        pytest.skip("CRM_TEST_DATABASE_URL required")
    engine = create_async_engine(url, poolclass=NullPool)
    sessions = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    guild_id = time.time_ns() // 1000
    async with sessions() as s:
        s.add(Guild(id=guild_id, name="Archive test"))
        await s.flush()
        application = RecruitmentApplication(guild_id=guild_id, user_id=2, reviewer_id=3,
            status="ACCEPTED", ticket_channel_id=guild_id + 1, answers=[{"label": "Опыт", "value": "2 года"}])
        s.add(application); await s.commit()
        app_id = application.id
    source = Mock(spec=discord.TextChannel)
    source.id = guild_id + 1; source.name = "recruit-test"; source.category = "old-category"
    source.overwrites = {"old-role": "old-permissions"}; source.edit = AsyncMock()
    source.jump_url = "https://discord.com/channels/1/2"
    log = Mock(spec=discord.TextChannel)
    log.id = guild_id + 2
    log.send = AsyncMock(return_value=SimpleNamespace(id=456))
    log.fetch_message = AsyncMock(return_value=SimpleNamespace(id=456))
    async def history(**kwargs):
        for item in getattr(log, "receipts", []):
            yield item
    log.receipts = []
    log.history = history
    guild = SimpleNamespace(id=guild_id, me=SimpleNamespace(id=9), filesize_limit=8_000_000,
        get_channel=lambda _: source, get_member=lambda _: None)
    monkeypatch.setattr(archive, "async_session_maker", sessions)
    monkeypatch.setattr(archive, "ensure_destination", AsyncMock(return_value=(log, "private-category", {"private": True})))
    monkeypatch.setattr(archive, "collect_messages", AsyncMock(return_value=[]))
    monkeypatch.setattr(archive, "archive_files", lambda *args: (b"zip", b"png", 1))
    yield SimpleNamespace(sessions=sessions, id=app_id, guild=guild, source=source, log=log)
    await engine.dispose()


@pytest.mark.asyncio
async def test_close_records_actor_and_sends_once(scenario):
    s = scenario
    result = await archive.archive_application(s.guild, s.id, 7)
    assert result.closed_by == 7 and result.closed_at and result.archive_message_id == 456
    await archive.archive_application(s.guild, s.id, 8)
    assert s.log.send.await_count == 1
    assert s.source.edit.call_args.kwargs["category"] == "private-category"
    async with s.sessions() as session:
        row = await session.get(RecruitmentApplication, s.id)
        assert row.closed_by == 7


@pytest.mark.asyncio
async def test_upload_failure_keeps_application_open_and_restores_channel(scenario):
    s = scenario
    s.log.send.side_effect = RuntimeError("Discord unavailable")
    with pytest.raises(RuntimeError):
        await archive.archive_application(s.guild, s.id, 7)
    async with s.sessions() as session:
        row = await session.get(RecruitmentApplication, s.id)
        assert row.closed_at is None and row.archive_message_id is None
    assert s.source.edit.call_args.kwargs["category"] == "old-category"
    assert s.source.edit.call_args.kwargs["overwrites"] == {"old-role": "old-permissions"}


@pytest.mark.asyncio
async def test_existing_closed_application_uses_historical_closer(scenario):
    s = scenario
    closed = datetime.datetime(2026, 9, 1, tzinfo=datetime.UTC).replace(tzinfo=None)
    async with s.sessions() as session:
        row = await session.get(RecruitmentApplication, s.id)
        row.closed_at = closed
        session.add(AuditLog(guild_id=s.guild.id, user_id=42, user_name="Original closer",
            action="RECRUITMENT_CLOSED", target_type="RECRUITMENT_APPLICATION", target_id=s.id))
        await session.commit()
    result = await archive.archive_application(s.guild, s.id)
    assert result.closed_at == closed and result.closed_by == 42


@pytest.mark.asyncio
async def test_pending_application_is_not_closed(scenario):
    s = scenario
    async with s.sessions() as session:
        row = await session.get(RecruitmentApplication, s.id); row.status = "PENDING"
        await session.commit()
    with pytest.raises(RecruitmentError):
        await archive.archive_application(s.guild, s.id, 7)
    s.log.send.assert_not_awaited()
    s.source.edit.assert_not_awaited()


@pytest.mark.asyncio
async def test_retry_recovers_discord_receipt_after_database_failure(scenario):
    s = scenario
    receipt = SimpleNamespace(id=123, author=s.guild.me, edit=AsyncMock(),
        embeds=[discord.Embed().set_footer(text=f"hector-recruitment-archive:{s.id}")])
    s.log.receipts = [receipt]
    result = await archive.archive_application(s.guild, s.id, 7)
    assert result.archive_message_id == 123
    receipt.edit.assert_awaited_once()
    s.log.send.assert_not_awaited()


@pytest.mark.asyncio
async def test_concurrent_close_has_one_receipt(scenario):
    s = scenario
    results = await asyncio.gather(archive.archive_application(s.guild, s.id, 7),
                                   archive.archive_application(s.guild, s.id, 8))
    assert results[0].closed_by == results[1].closed_by
    s.log.send.assert_awaited_once()


@pytest.mark.asyncio
async def test_archive_configuration_is_private_and_persisted(scenario):
    s = scenario
    default_role, bot, admin, recruiter = [Mock() for _ in range(4)]
    admin.is_default.return_value = False
    category = Mock(spec=discord.CategoryChannel); category.id = 44
    log = Mock(spec=discord.TextChannel); log.id = 55
    guild = SimpleNamespace(id=s.guild.id, default_role=default_role, me=bot, text_channels=[],
        get_channel=lambda _: None, get_role=lambda role_id: {111: admin, 222: recruiter}.get(role_id),
        create_category=AsyncMock(return_value=category), create_text_channel=AsyncMock(return_value=log))
    async with s.sessions() as session:
        session.add(RecruitmentSettings(guild_id=guild.id))
        session.add(StaffRole(guild_id=guild.id, role_id=111, role_type="admin"))
        session.add(StaffRole(guild_id=guild.id, role_id=222, role_type="moderator"))
        await session.commit()
    _, _, permissions = await real_ensure_destination(guild)
    assert permissions[default_role].view_channel is False
    assert permissions[bot].attach_files is True
    assert permissions[admin].view_channel is True
    assert recruiter not in permissions
    assert guild.create_text_channel.call_args.kwargs["overwrites"] == permissions
    async with s.sessions() as session:
        db_guild = await session.get(Guild, guild.id)
        from sqlalchemy import select
        settings = await session.scalar(select(RecruitmentSettings).where(RecruitmentSettings.guild_id == guild.id))
        assert settings.archive_channel_id == 55 and db_guild.archive_category_id == 44
