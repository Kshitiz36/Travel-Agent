from email.message import EmailMessage
import html
import os
from pathlib import Path
import re
import smtplib
import ssl
from typing import Any

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PLACEHOLDER_PREFIXES = ("your_", "replace_", "add_")


def _clean_env(name: str, default: str = "") -> str:
    value = os.getenv(name, default).strip()
    if value.lower().startswith(_PLACEHOLDER_PREFIXES):
        return ""
    return value


def is_email_configured() -> bool:
    """Return True if SMTP sender credentials are configured in .env."""
    host = _clean_env("SMTP_HOST", "smtp.gmail.com")
    user = _clean_env("SMTP_USER")
    password = _clean_env("SMTP_PASSWORD")
    return bool(host and user and password)


def is_valid_email(address: str) -> bool:
    """Validate basic email format."""
    return bool(_EMAIL_RE.match((address or "").strip()))


def _slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", (text or "trip").lower()).strip("-")
    return cleaned or "trip"


def _inline_md_to_html(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code style='background:#fdf3dc;padding:1px 4px;border-radius:3px;'>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(^|[\s(])\*([^*\n]+)\*(?=[\s).,;:!?]|$)", r"\1<em>\2</em>", escaped)
    escaped = re.sub(
        r"\[([^\]]+)\]\((https?://[^\s)]+)\)",
        r"<a href='\2' style='color:#c81e1e;'>\1</a>",
        escaped,
    )
    return escaped


def _markdown_to_email_html(md: str) -> str:
    """Lightweight safe Markdown-to-HTML converter for email clients."""
    lines = (md or "").replace("\r\n", "\n").split("\n")
    out: list[str] = []
    i = 0

    def is_sep(line: str) -> bool:
        t = line.strip()
        return "-" in t and bool(re.fullmatch(r"\|?[\s:|\-]+\|?", t))

    def split_row(line: str) -> list[str]:
        t = line.strip().strip("|")
        return [c.strip() for c in t.split("|")]

    while i < len(lines):
        trimmed = lines[i].strip()
        if not trimmed:
            i += 1
            continue

        if re.fullmatch(r"(---+|\*\*\*+|___+)", trimmed):
            out.append("<hr style='border:0;border-top:1px solid #ebd8b7;margin:18px 0;'>")
            i += 1
            continue

        h_match = re.match(r"^(#{1,4})\s+(.*)$", trimmed)
        if h_match:
            level = len(h_match.group(1))
            sizes = {1: "20px", 2: "17px", 3: "15px", 4: "14px"}
            border = "border-bottom:1px solid #ebd8b7;padding-bottom:4px;" if level == 2 else ""
            out.append(
                f"<h{level} style='color:#231815;font-size:{sizes[level]};margin:18px 0 8px;{border}'>"
                f"{_inline_md_to_html(h_match.group(2))}</h{level}>"
            )
            i += 1
            continue

        if "|" in trimmed and i + 1 < len(lines) and is_sep(lines[i + 1]):
            headers = split_row(trimmed)
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and "|" in lines[i].strip() and lines[i].strip():
                rows.append(split_row(lines[i]))
                i += 1
            th = "".join(
                f"<th style='background:#fdf3dc;border:1px solid #ebd8b7;padding:8px 10px;text-align:left;font-size:13px;'>{_inline_md_to_html(h)}</th>"
                for h in headers
            )
            tb = "".join(
                "<tr>"
                + "".join(
                    f"<td style='border:1px solid #ebd8b7;padding:8px 10px;vertical-align:top;font-size:13px;'>{_inline_md_to_html(r[idx] if idx < len(r) else '')}</td>"
                    for idx in range(len(headers))
                )
                + "</tr>"
                for r in rows
            )
            out.append(
                "<table style='width:100%;border-collapse:collapse;margin:12px 0;'>"
                f"<thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table>"
            )
            continue

        if re.match(r"^[-*+]\s+", trimmed):
            items: list[str] = []
            while i < len(lines) and re.match(r"^[-*+]\s+", lines[i].strip()):
                items.append(
                    f"<li style='margin:3px 0;'>{_inline_md_to_html(re.sub(r'^[-*+]\s+', '', lines[i].strip()))}</li>"
                )
                i += 1
            out.append(f"<ul style='margin:8px 0 12px;padding-left:20px;'>{''.join(items)}</ul>")
            continue

        if re.match(r"^\d+\.\s+", trimmed):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append(
                    f"<li style='margin:3px 0;'>{_inline_md_to_html(re.sub(r'^\d+\.\s+', '', lines[i].strip()))}</li>"
                )
                i += 1
            out.append(f"<ol style='margin:8px 0 12px;padding-left:20px;'>{''.join(items)}</ol>")
            continue

        out.append(f"<p style='margin:8px 0;line-height:1.6;'>{_inline_md_to_html(trimmed)}</p>")
        i += 1

    return "\n".join(out)


def _build_email_html(summary_md: str, members: dict[str, Any]) -> str:
    origin = html.escape(str(members.get("Trip_from", "")))
    dest = html.escape(str(members.get("Trip_To", "")))
    duration = html.escape(str(members.get("Duration_days", "")))
    travelers = html.escape(str(members.get("People", "")))
    start_date = html.escape(str(members.get("expected_plan_date", "")))
    try:
        budget_str = f"₹{int(members.get('budget', 0)):,}"
    except (TypeError, ValueError):
        budget_str = html.escape(str(members.get("budget", "")))

    body_html = _markdown_to_email_html(summary_md)
    return f"""<!DOCTYPE html>
<html>
<body style="margin:0;padding:24px;background:#fffaf0;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif;color:#231815;">
  <div style="max-width:720px;margin:0 auto;background:#ffffff;border:1px solid #ebd8b7;border-radius:12px;overflow:hidden;">
    <div style="background:linear-gradient(135deg,#c81e1e 0%,#dc2626 100%);padding:20px 24px;border-bottom:4px solid #facc15;">
      <h1 style="margin:0;color:#fef9c3;font-size:20px;">Your Trip Itinerary: {origin} → {dest}</h1>
      <p style="margin:6px 0 0;color:#fde68a;font-size:13px;">{duration} days · {travelers} travelers · Starting {start_date} · Budget {budget_str}</p>
    </div>
    <div style="padding:20px 24px;font-size:14px;">
      {body_html}
    </div>
    <div style="padding:14px 24px;background:#fdf3dc;border-top:1px solid #ebd8b7;font-size:12px;color:#6e5240;">
      A Markdown copy of your itinerary is attached. Please verify live prices, schedules, and availability before booking.
    </div>
  </div>
</body>
</html>"""


def send_itinerary_email(
    to_email: str,
    summary_md: str,
    members: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Send the generated trip itinerary to the specified email address."""
    recipient = (to_email or "").strip()
    members = members or {}

    if not recipient:
        return {"sent": False, "skipped": True, "to": "", "message": "No email address provided."}

    if not is_valid_email(recipient):
        return {
            "sent": False,
            "skipped": False,
            "to": recipient,
            "message": f"Invalid email address: {recipient}",
        }

    if not is_email_configured():
        return {
            "sent": False,
            "skipped": False,
            "to": recipient,
            "message": "Email service is not configured. Add SMTP_HOST, SMTP_PORT, SMTP_USER, and SMTP_PASSWORD to your .env file.",
        }

    smtp_host = _clean_env("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(_clean_env("SMTP_PORT", "587") or "587")
    smtp_user = _clean_env("SMTP_USER")
    smtp_password = _clean_env("SMTP_PASSWORD")
    smtp_from = _clean_env("SMTP_FROM") or smtp_user

    origin = members.get("Trip_from", "Origin")
    dest = members.get("Trip_To", "Destination")
    days = members.get("Duration_days", "")
    subject = f"Your Trip Itinerary: {origin} to {dest}" + (f" ({days} days)" if days else "")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = smtp_from
    msg["To"] = recipient
    msg.set_content(summary_md or "No itinerary summary was generated.")
    msg.add_alternative(_build_email_html(summary_md, members), subtype="html")

    filename = f"{_slugify(str(dest))}-itinerary.md"
    msg.add_attachment(
        (summary_md or "").encode("utf-8"),
        maintype="text",
        subtype="markdown",
        filename=filename,
    )

    try:
        context = ssl.create_default_context()
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, context=context, timeout=20) as server:
                server.login(smtp_user, smtp_password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
                server.starttls(context=context)
                server.login(smtp_user, smtp_password)
                server.send_message(msg)

        return {
            "sent": True,
            "skipped": False,
            "to": recipient,
            "message": f"Itinerary emailed to {recipient}.",
        }
    except Exception as exc:
        return {
            "sent": False,
            "skipped": False,
            "to": recipient,
            "message": f"Failed to send email to {recipient}: {exc}",
        }


def email_sender(state: dict[str, Any]) -> dict[str, Any]:
    """LangGraph node that emails the final summary if a recipient address was supplied."""
    members = state.get("members") or {}
    to_email = (state.get("email") or members.get("email") or "").strip()
    summary = state.get("summary") or ""
    status = send_itinerary_email(to_email=to_email, summary_md=summary, members=members)
    return {"email_status": status}
