import os
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import discord
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from database import session as database_session
from database.models import ApplicationKind, Guild, RecruitmentStaffRole
from modules.recruitment.service import RecruitmentError, RecruitmentService
from utils.permissions import PermissionChecker


@pytest_asyncio.fixture
async def panels(monkeypatch):
    url = os.getenv("CRM_TEST_DATABASE_URL")
    if not url:
        pytest.skip("CRM_TEST_DATABASE_URL required")
    engine = create_async_engine(url, poolclass=NullPool)
    sessions = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    guild_id = time.time_ns() // 1000
    async with sessions() as session:
        session.add(Guild(id=guild_id, name="Panel test"))
        await session.flush()
        settings = {}
        for kind in ApplicationKind:
            row = await RecruitmentService.get_or_create_settings(session, guild_id, kind)
            row.ticket_category_id = 100
            row.panel_message_id = 101
            settings[kind] = row
        settings[ApplicationKind.AIRCRAFT].applicant_role_id = 92
        session.add(RecruitmentStaffRole(settings_id=settings[ApplicationKind.ALLIANCE].id, role_id=93))
        session.add(RecruitmentStaffRole(settings_id=settings[ApplicationKind.AIRCRAFT].id, role_id=94))
        await session.commit()

    def role(role_id):
        value = Mock(spec=discord.Role, id=role_id, mention=f"<@&{role_id}>", mentionable=False)
        value.is_default.return_value = role_id == guild_id
        return value

    def user(user_id, roles=(), admin=False):
        value = Mock(spec=discord.Member, id=user_id, mention=f"<@{user_id}>",
            roles=list(roles), guild_permissions=discord.Permissions(administrator=admin))
        value.name = "tester"
        return value

    roles = {value: role(value) for value in (guild_id, 92, 93, 94)}
    category = Mock(spec=discord.CategoryChannel)
    channel = Mock(spec=discord.TextChannel, id=guild_id + 1)
    channel.send = AsyncMock(return_value=SimpleNamespace(id=guild_id + 2))
    channel.delete = AsyncMock()
    channel.permissions_for.return_value = discord.Permissions(mention_everyone=True)
    guild = SimpleNamespace(id=guild_id, default_role=roles[guild_id], me=user(99, admin=True),
        get_channel=lambda _: category, get_role=roles.get, get_member=lambda _: None,
        create_text_channel=AsyncMock(return_value=channel))
    monkeypatch.setattr(database_session, "async_session_maker", sessions)
    yield SimpleNamespace(settings=settings, roles=roles, member=user, guild=guild, channel=channel, sessions=sessions)
    await engine.dispose()


def interaction(panels, member, channel_id=None):
    return SimpleNamespace(guild=panels.guild, guild_id=panels.guild.id, user=member,
                           channel_id=panels.channel.id if channel_id is None else channel_id)


@pytest.mark.asyncio
async def test_sales_requires_buyer_role_at_submission_and_pings_only_sales_staff(panels):
    settings = panels.settings[ApplicationKind.AIRCRAFT]
    with pytest.raises(RecruitmentError, match="роль покупателя"):
        await RecruitmentService.create_application(interaction(panels, panels.member(90)), settings.id, [])
    panels.guild.create_text_channel.assert_not_awaited()

    buyer = panels.member(90, [panels.roles[92]])
    result = await RecruitmentService.create_application(
        interaction(panels, buyer), settings.id, [{"label": "Количество", "value": "3"}],
    )
    assert result.kind == ApplicationKind.AIRCRAFT
    overwrites = panels.guild.create_text_channel.call_args.kwargs["overwrites"]
    assert overwrites[panels.guild.default_role].view_channel is False
    assert overwrites[buyer].view_channel is True
    assert panels.roles[94] in overwrites
    assert panels.roles[93] not in overwrites and panels.roles[92] not in overwrites
    sent = panels.channel.send.call_args.kwargs
    assert sent["allowed_mentions"].to_dict() == {"users": [90], "roles": [94], "replied_user": True, "parse": []}
    assert sent["content"] == "<@90> <@&94>"


@pytest.mark.asyncio
async def test_open_applications_and_handling_are_isolated_by_kind(panels):
    buyer = panels.member(90, [panels.roles[92]])
    application = await RecruitmentService.create_application(
        interaction(panels, buyer), panels.settings[ApplicationKind.AIRCRAFT].id, [],
    )
    async with panels.sessions() as session:
        assert await RecruitmentService.active_for_user(session, panels.guild.id, buyer.id, ApplicationKind.ALLIANCE) is None
        assert await RecruitmentService.active_for_user(session, panels.guild.id, buyer.id, ApplicationKind.AIRCRAFT)
        for member in [buyer, panels.member(91, [panels.roles[93]]), panels.member(95, admin=True)]:
            assert not await PermissionChecker.is_recruitment_staff(interaction(panels, member), session, application)
    seller = panels.member(96, [panels.roles[94]])
    with pytest.raises(RecruitmentError, match="сотрудника"):
        await RecruitmentService.review(interaction(panels, seller, channel_id=999), application.id, "ACCEPTED")
    result = await RecruitmentService.review(interaction(panels, seller), application.id, "ACCEPTED")
    assert result.status == "ACCEPTED" and result.reviewer_id == seller.id


@pytest.mark.asyncio
async def test_unavailable_ping_rolls_back_order(panels):
    panels.channel.permissions_for.return_value = discord.Permissions.none()
    buyer = panels.member(90, [panels.roles[92]])
    settings = panels.settings[ApplicationKind.AIRCRAFT]
    with pytest.raises(RecruitmentError, match="пинга"):
        await RecruitmentService.create_application(interaction(panels, buyer), settings.id, [])
    panels.channel.delete.assert_awaited_once()
    panels.channel.send.assert_not_awaited()
    async with panels.sessions() as session:
        assert await RecruitmentService.active_for_user(session, panels.guild.id, buyer.id, ApplicationKind.AIRCRAFT) is None
