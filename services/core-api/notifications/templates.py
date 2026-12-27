"""HTML and plain-text email templates for TalentTrace transactional notifications."""

from __future__ import annotations

from html import escape
from typing import Any

TEMPLATE_CATALOG: dict[str, dict[str, str]] = {
    "assessment": {
        "eyebrow": "PRACTICAL ASSESSMENT",
        "accent": "#FF5734",
        "cta_label": "Open Assessment",
    },
    "verification": {
        "eyebrow": "COMPETENCY & EVIDENCE",
        "accent": "#BE94F5",
        "cta_label": "View Verification Status",
    },
    "interview": {
        "eyebrow": "CAMPUS INTERVIEW",
        "accent": "#FCCC42",
        "cta_label": "Review Interview Slot",
    },
    "offer": {
        "eyebrow": "PLACEMENT OFFER",
        "accent": "#10B981",
        "cta_label": "Review Offer Details",
    },
    "integrity": {
        "eyebrow": "INTEGRITY REVIEW REQUIRED",
        "accent": "#D97706",
        "cta_label": "Inspect Integrity Dossier",
    },
    "security": {
        "eyebrow": "SECURITY ALERT",
        "accent": "#EF4444",
        "cta_label": "Review Active Sessions",
    },
    "system": {
        "eyebrow": "INSTITUTIONAL NOTICE",
        "accent": "#151313",
        "cta_label": "Open Workspace",
    },
}


def render_email_bundle(
    *,
    template_key: str,
    title: str,
    body: str,
    institution_name: str = "TalentTrace",
    action_url: str = "",
    metadata: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Renders (plain_text, html_body) using TalentTrace Warm White / Ink Black palette."""
    meta = TEMPLATE_CATALOG.get(template_key, TEMPLATE_CATALOG["system"])
    eyebrow = meta["eyebrow"]
    accent = meta["accent"]
    cta_label = meta["cta_label"]

    plain_lines = [
        f"{institution_name} — {eyebrow}",
        "",
        title,
        "",
        body,
    ]
    if metadata:
        plain_lines.append("")
        for k, v in metadata.items():
            plain_lines.append(f"- {k}: {v}")
    if action_url:
        plain_lines.extend(["", f"{cta_label}: {action_url}"])
    plain_lines.extend(["", "Skills. Evidence. Opportunities. — TalentTrace"])
    plain_text = "\n".join(plain_lines)

    meta_rows = ""
    if metadata:
        rows = "".join(
            f"<tr><td style='padding:6px 10px;border-bottom:1px solid #E5E5E0;font-weight:600;color:#151313;'>{escape(str(k))}</td>"
            f"<td style='padding:6px 10px;border-bottom:1px solid #E5E5E0;color:#4B5563;'>{escape(str(v))}</td></tr>"
            for k, v in metadata.items()
        )
        meta_rows = f"<table style='width:100%;border-collapse:collapse;margin:16px 0;font-size:13px;'>{rows}</table>"

    cta_html = ""
    if action_url:
        cta_html = (
            f"<p style='margin:24px 0 8px;'>"
            f"<a href='{escape(action_url)}' style='display:inline-block;background:#FF5734;color:#FFFFFF;"
            f"text-decoration:none;font-weight:700;padding:12px 22px;border-radius:10px;border:2px solid #151313;'>"
            f"{escape(cta_label)} &rarr;</a></p>"
        )

    html_body = f"""<!doctype html>
<html lang="en">
<body style="margin:0;padding:24px;background:#F7F7F5;font-family:'Segoe UI',Arial,sans-serif;color:#151313;">
  <div style="max-width:600px;margin:0 auto;background:#FFFFFF;border:2px solid #151313;border-radius:16px;overflow:hidden;">
    <div style="height:8px;background:{accent};"></div>
    <div style="padding:28px;">
      <p style="margin:0 0 8px;font-size:11px;font-weight:700;letter-spacing:0.12em;color:#6B7280;">{escape(institution_name.upper())} &bull; {escape(eyebrow)}</p>
      <h1 style="margin:0 0 14px;font-size:22px;line-height:1.3;color:#151313;">{escape(title)}</h1>
      <p style="margin:0 0 16px;font-size:15px;line-height:1.6;color:#374151;">{escape(body)}</p>
      {meta_rows}
      {cta_html}
      <hr style="border:none;border-top:1px solid #E5E5E0;margin:24px 0 14px;" />
      <p style="margin:0;font-size:12px;color:#6B7280;">TalentTrace &mdash; From Claimed Skills to Demonstrated Capabilities.</p>
    </div>
  </div>
</body>
</html>"""
    return plain_text, html_body
