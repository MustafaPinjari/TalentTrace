"""HTML and plain-text email templates featuring official TalentTrace branding."""

from __future__ import annotations

from html import escape
from typing import Any

TEMPLATE_CATALOG: dict[str, dict[str, str]] = {
    "student_invitation": {
        "eyebrow": "STUDENT INVITATION",
        "accent": "#BE94F5",
        "cta_label": "Accept Institutional Invite",
    },
    "tp_officer_invitation": {
        "eyebrow": "T&P OFFICER INVITATION",
        "accent": "#FCCC42",
        "cta_label": "Activate Officer Access",
    },
    "recruiter_invitation": {
        "eyebrow": "RECRUITER INVITATION",
        "accent": "#FF5734",
        "cta_label": "Join Recruiter Portal",
    },
    "university_admin_invitation": {
        "eyebrow": "ADMINISTRATION INVITATION",
        "accent": "#151313",
        "cta_label": "Activate Governance Role",
    },
    "invitation": {
        "eyebrow": "INSTITUTIONAL INVITATION",
        "accent": "#BE94F5",
        "cta_label": "Accept Invitation",
    },
    "password_recovery": {
        "eyebrow": "PASSWORD RECOVERY",
        "accent": "#FF5734",
        "cta_label": "Reset Account Password",
    },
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
    "badge": {
        "eyebrow": "ACHIEVEMENT BADGE AWARDED",
        "accent": "#FCCC42",
        "cta_label": "View Verified Credential",
    },
    "interview": {
        "eyebrow": "CAMPUS INTERVIEW SCHEDULED",
        "accent": "#FCCC42",
        "cta_label": "Review Interview Slot",
    },
    "interview_reminder": {
        "eyebrow": "UPCOMING INTERVIEW REMINDER",
        "accent": "#FCCC42",
        "cta_label": "Confirm Interview Time",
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

_BRAND_SVG = (
    "<svg width='32' height='32' viewBox='0 0 48 48' fill='none' xmlns='http://www.w3.org/2000/svg' "
    "style='vertical-align:middle;margin-right:10px;'>"
    "<path d='M11 32C6 29 7 21 18 15C29 9 40 10 41 16C42 22 33 30 22 34' stroke='#BE94F5' stroke-width='3' stroke-linecap='round'/>"
    "<path d='M21 18H29V35C29 37.7614 26.7614 40 24 40C21.2386 40 19 37.7614 19 35V20C19 18.8954 19.8954 18 21 18Z' fill='#7C4DFF'/>"
    "<path d='M9 17C9 13.6863 11.6863 11 15 11H31C27 11 23 15 21 21H12C10.3431 21 9 19.6569 9 17Z' fill='#FF5734'/>"
    "<path d='M21 21C22.8 14.8 27 11 33.5 11C36.5376 11 39 13.4624 39 16.5C39 18.9853 36.9853 21 34.5 21H21Z' fill='#FCCC42'/>"
    "<path d='M35 5L36.3 8.2L39.5 9.5L36.3 10.8L35 14L33.7 10.8L30.5 9.5L33.7 8.2L35 5Z' fill='#FCCC42'/>"
    "</svg>"
)


def render_email_bundle(
    *,
    template_key: str,
    title: str,
    body: str,
    institution_name: str = "TalentTrace",
    action_url: str = "",
    metadata: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Renders (plain_text, html_body) using TalentTrace Warm White / Ink Black palette and emblem."""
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
            if any(sec in str(k).lower() for sec in ("password", "secret")):
                continue
            plain_lines.append(f"- {k}: {v}")
    if action_url:
        plain_lines.extend(["", f"{cta_label}: {action_url}"])
    plain_lines.extend(["", "Verify · Develop · Place — TalentTrace"])
    plain_text = "\n".join(plain_lines)

    meta_rows = ""
    if metadata:
        rows = "".join(
            f"<tr><td style='padding:6px 10px;border-bottom:1px solid #E5E5E0;font-weight:600;color:#151313;'>{escape(str(k))}</td>"
            f"<td style='padding:6px 10px;border-bottom:1px solid #E5E5E0;color:#4B5563;'>{escape(str(v))}</td></tr>"
            for k, v in metadata.items()
            if not any(sec in str(k).lower() for sec in ("password", "secret"))
        )
        if rows:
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
<body style="margin:0;padding:24px;background:#F7F7F5;font-family:'Kodchasan','Segoe UI',Arial,sans-serif;color:#151313;">
  <div style="max-width:600px;margin:0 auto;background:#FFFFFF;border:2px solid #151313;border-radius:16px;overflow:hidden;">
    <div style="height:8px;background:{accent};"></div>
    <div style="padding:24px 28px;">
      <div style="margin:0 0 18px;padding-bottom:14px;border-bottom:1px solid #E5E5E0;">
        {_BRAND_SVG}
        <span style="font-size:18px;font-weight:800;color:#151313;vertical-align:middle;">Talent<span style="color:#FF5734;">Trace</span></span>
      </div>
      <p style="margin:0 0 8px;font-size:11px;font-weight:700;letter-spacing:0.12em;color:#6E6A68;">{escape(institution_name.upper())} &bull; {escape(eyebrow)}</p>
      <h1 style="margin:0 0 14px;font-size:21px;line-height:1.3;color:#151313;">{escape(title)}</h1>
      <p style="margin:0 0 16px;font-size:14px;line-height:1.6;color:#374151;">{escape(body)}</p>
      {meta_rows}
      {cta_html}
      <hr style="border:none;border-top:1px solid #E5E5E0;margin:24px 0 14px;" />
      <p style="margin:0;font-size:12px;color:#6E6A68;">TalentTrace &mdash; Verify &bull; Develop &bull; Place</p>
    </div>
  </div>
</body>
</html>"""
    return plain_text, html_body
