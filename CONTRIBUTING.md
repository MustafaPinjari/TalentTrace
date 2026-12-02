# Contributing to TalentTrace

Thank you for contributing to **TalentTrace** (Team Chaos — Quasar 5.0, PS03).

## Development Principles

1. **No Docker / Kubernetes**: All services run natively in local development using dedicated virtual environments and locally installed databases.
2. **Framework Conventions First**: Always use official CLI generators (`npx create-next-app`, `flutter pub add`, `django-admin`, `manage.py`) rather than hand-crafting boilerplate.
3. **Human-in-the-Loop Governance**: AI agents in `services/agent-api` must never bypass human approval for final placement or eligibility decisions.
4. **No Secrets in Git**: Keep `.env` files local; update `.env.example` when introducing new configuration keys.
5. **Commit Lockfiles**: Always keep `package-lock.json`, `pubspec.lock`, and frozen `requirements.txt` files updated and committed.

## Branch & Commit Workflow

- Base branch: `main`
- Feature branches: `feat/<scope>-<short-description>`
- Fix branches: `fix/<scope>-<short-description>`
- Docs branches: `docs/<short-description>`

Use Conventional Commits:
- `feat(web): ...`
- `feat(mobile): ...`
- `feat(core-api): ...`
- `feat(agent-api): ...`
- `docs: ...`
- `chore: ...`

## Verification Before Opening a PR

- **Web (`apps/web`)**: `npm run lint` and `npm run build`
- **Mobile (`apps/mobile`)**: `flutter pub get` and `flutter analyze`
- **Core API (`services/core-api`)**: `python manage.py check`
- **Agent API (`services/agent-api`)**: `pytest` and `/health` verification
