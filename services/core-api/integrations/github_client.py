"""GitHub OAuth and REST API client with strict scope & rate-limit handling."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from django.conf import settings


class GitHubConfigurationError(RuntimeError):
    """Raised when live GitHub OAuth credentials are missing in environment."""


class GitHubApiError(RuntimeError):
    """Raised when GitHub REST/OAuth returns an error or rate-limit block."""


def is_github_oauth_configured() -> bool:
    return bool(
        (settings.GITHUB_CLIENT_ID or "").strip()
        and (settings.GITHUB_CLIENT_SECRET or "").strip()
    )


def build_authorize_url(state: str) -> str:
    if not is_github_oauth_configured():
        raise GitHubConfigurationError(
            "GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET must be configured in server environment."
        )
    params = urllib.parse.urlencode(
        {
            "client_id": settings.GITHUB_CLIENT_ID.strip(),
            "redirect_uri": settings.GITHUB_REDIRECT_URI,
            "scope": "read:user public_repo",
            "state": state,
        }
    )
    return f"https://github.com/login/oauth/authorize?{params}"


def exchange_code_for_token(code: str) -> dict[str, Any]:
    if not is_github_oauth_configured():
        raise GitHubConfigurationError(
            "GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET must be configured in server environment."
        )
    payload = urllib.parse.urlencode(
        {
            "client_id": settings.GITHUB_CLIENT_ID.strip(),
            "client_secret": settings.GITHUB_CLIENT_SECRET.strip(),
            "code": code.strip(),
            "redirect_uri": settings.GITHUB_REDIRECT_URI,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://github.com/login/oauth/access_token",
        data=payload,
        headers={"Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise GitHubApiError(f"GitHub token exchange failed: {exc}") from exc

    if not data.get("access_token"):
        raise GitHubApiError(data.get("error_description") or "GitHub did not return an access_token.")
    return data


def _github_get(path: str, access_token: str) -> Any:
    url = f"https://api.github.com{path}"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "TalentTrace-Platform",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 403 and exc.headers.get("X-RateLimit-Remaining") == "0":
            raise GitHubApiError("GitHub API rate limit exceeded; retry later.") from exc
        raise GitHubApiError(f"GitHub API HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise GitHubApiError(f"GitHub API request failed: {exc}") from exc


def fetch_github_user(access_token: str) -> dict[str, Any]:
    return _github_get("/user", access_token)


def fetch_user_repositories(access_token: str) -> list[dict[str, Any]]:
    repos = _github_get("/user/repos?visibility=public&sort=updated&per_page=30", access_token)
    if not isinstance(repos, list):
        return []
    return [
        {
            "full_name": r.get("full_name", ""),
            "html_url": r.get("html_url", ""),
            "default_branch": r.get("default_branch", "main"),
            "language": r.get("language") or "",
            "private": bool(r.get("private", False)),
            "stargazers_count": int(r.get("stargazers_count", 0) or 0),
            "description": r.get("description") or "",
            "updated_at": r.get("updated_at") or "",
        }
        for r in repos
        if not r.get("private", False)
    ]


def fetch_repo_commit_signals(access_token: str, repo_full_name: str, github_login: str) -> dict[str, Any]:
    repo_meta = _github_get(f"/repos/{repo_full_name}", access_token)
    if repo_meta.get("private"):
        raise GitHubApiError("Private repositories are blocked under minimal public_repo verification scope.")
    commits = _github_get(f"/repos/{repo_full_name}/commits?per_page=20", access_token)
    if not isinstance(commits, list):
        commits = []

    try:
        pulls = _github_get(f"/repos/{repo_full_name}/pulls?state=all&per_page=15", access_token)
    except GitHubApiError:
        pulls = []
    if not isinstance(pulls, list):
        pulls = []

    pr_count = len(pulls)
    merged_pr_count = sum(1 for pr in pulls if pr.get("merged_at"))
    recent_prs_summary = [
        {
            "number": int(pr.get("number", 0) or 0),
            "title": str(pr.get("title", ""))[:120],
            "state": str(pr.get("state", "open")),
            "merged": bool(pr.get("merged_at")),
            "author_login": str(((pr.get("user") or {}).get("login")) or "").lower(),
        }
        for pr in pulls[:10]
    ]

    author_matches = 0
    recent_summary: list[dict[str, str]] = []
    for c in commits:
        author_login = ((c.get("author") or {}).get("login") or "").lower()
        if author_login and author_login == github_login.lower():
            author_matches += 1
        commit_obj = c.get("commit") or {}
        recent_summary.append(
            {
                "sha": str(c.get("sha", ""))[:10],
                "message": str(commit_obj.get("message", "")).splitlines()[0][:120],
                "author_login": author_login or "unlinked",
                "date": str((commit_obj.get("author") or {}).get("date", "")),
            }
        )

    lang = repo_meta.get("language") or ""
    signals = [lang] if lang else []
    desc = f"{repo_meta.get('description') or ''} {' '.join(r['message'] for r in recent_summary)}".lower()
    for kw, label in [
        ("django", "Django"),
        ("fastapi", "FastAPI"),
        ("postgres", "PostgreSQL"),
        ("react", "React"),
        ("next", "Next.js"),
        ("flutter", "Flutter"),
        ("test", "Testing"),
        ("docker", "Docker"),
    ]:
        if kw in desc and label not in signals:
            signals.append(label)

    return {
        "repo_full_name": repo_meta.get("full_name", repo_full_name),
        "repo_url": repo_meta.get("html_url", f"https://github.com/{repo_full_name}"),
        "default_branch": repo_meta.get("default_branch", "main"),
        "primary_language": lang,
        "stars_count": int(repo_meta.get("stargazers_count", 0) or 0),
        "commit_count": len(commits),
        "author_commit_count": author_matches,
        "pr_count": pr_count,
        "merged_pr_count": merged_pr_count,
        "recent_commits_summary": recent_summary[:10],
        "recent_prs_summary": recent_prs_summary,
        "detected_signals": signals,
        "advisory_notes": (
            f"Inspected {len(commits)} recent commit(s) ({author_matches} matching @{github_login}) and "
            f"{pr_count} pull request(s) ({merged_pr_count} merged). "
            "Repository metadata, commits, and PRs remain advisory until T&P officer review."
        ),
    }
