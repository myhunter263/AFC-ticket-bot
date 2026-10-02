"""Offline, escaped HTML and paginated PNG exports of Discord recruitment history."""
from __future__ import annotations

import html
import io
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def archive_files(title: str, summary: list[str], records: list[dict]) -> tuple[bytes, bytes, int]:
    fonts = [Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
             Path("C:/Windows/Fonts/segoeui.ttf")]
    font = ImageFont.truetype(str(next(p for p in fonts if p.exists())), 22)
    lines = [(title, "#b8d887")]
    lines += [(line, "#dcddde") for line in summary]
    for record in records:
        lines += [("", "#dcddde"), (record["heading"], "#b8d887")]
        lines += [(line, "#dcddde") for line in record["body"].splitlines()]

    wrapped = []
    for text, color in lines:
        for paragraph in text.splitlines() or [""]:
            line = ""
            for char in paragraph.expandtabs(4):
                if line and font.getlength(line + char) > 1000:
                    wrapped.append((line, color))
                    line = ""
                line += char
            wrapped.append((line, color))

    pages = [wrapped[start:start + 48] for start in range(0, len(wrapped), 48)]
    document = ["<!doctype html><meta charset='utf-8'>",
                "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none'; style-src 'unsafe-inline'\">",
                ("<style>body{background:#313338;color:#dcddde;font:16px sans-serif;padding:32px}"
                 "pre{white-space:pre-wrap;overflow-wrap:anywhere}h1,h3,a{color:#b8d887}</style>"),
                f"<h1>{html.escape(title)}</h1><pre>{html.escape(chr(10).join(summary))}</pre>"]
    for record in records:
        document.append(f"<h3>{html.escape(record['heading'])}</h3><pre>{html.escape(record['body'])}</pre>")
    buffer = io.BytesIO()
    preview = b""
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr("transcript.html", "\n".join(document).encode("utf-8"))
        for index, page in enumerate(pages, 1):
            height = max(300, len(page) * 30 + 110)
            image = Image.new("RGB", (1100, height), "#313338")
            draw = ImageDraw.Draw(image)
            for offset, (text, color) in enumerate(page):
                draw.text((50, 40 + offset * 30), text, font=font, fill=color)
            draw.text((50, height - 45), f"Hector | {index}/{len(pages)} | UTC", font=font, fill="#a0a0a0")
            out = io.BytesIO(); image.save(out, "PNG")
            data = out.getvalue()
            if index == 1:
                preview = data
            bundle.writestr(f"conversation-{index:04d}.png", data)
    return buffer.getvalue(), preview, len(pages)


async def collect_messages(channel) -> list[dict]:
    records = []
    async for message in channel.history(limit=None, oldest_first=True):
        body = [message.clean_content or ""]
        if message.reference and message.reference.message_id:
            body.append(f"Ответ на сообщение: {message.reference.message_id}")
        for embed in message.embeds:
            body += [embed.title or "", embed.description or ""]
            body += [f"{field.name}: {field.value}" for field in embed.fields]
            if embed.image and embed.image.url:
                body.append(f"Изображение: {embed.image.url}")
        for attachment in message.attachments:
            body.append(f"Вложение: {attachment.filename} ({attachment.size} байт)\n{attachment.url}")
        for sticker in message.stickers:
            body.append(f"Стикер: {sticker.name} — {sticker.url}")
        if message.reactions:
            body.append("Реакции: " + ", ".join(f"{r.emoji} × {r.count}" for r in message.reactions))
        if message.edited_at:
            body.append(f"Изменено: {message.edited_at.isoformat()}")
        body.append(f"Оригинал: {message.jump_url}")
        records.append({"heading": f"{message.created_at:%d.%m.%Y %H:%M:%S} UTC | "
                        f"{message.author.display_name} ({message.author.id}) | ID {message.id}",
                        "body": "\n".join(body)})
    return records
