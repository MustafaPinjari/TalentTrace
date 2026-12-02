# Git Workflow

## Branching Model

- `main`: Always buildable, lint-clean, and verified.
- Feature branches: `feat/<scope>-<short-description>` (e.g., `feat/core-api-tenant-models`)
- Bug fix branches: `fix/<scope>-<short-description>`
- Documentation branches: `docs/<short-description>`

## Commit Convention (Conventional Commits)

- `feat(web): ...`
- `feat(mobile): ...`
- `feat(core-api): ...`
- `feat(agent-api): ...`
- `docs: ...`
- `chore: ...`

## Commit Hygiene

- Never commit `.env`, `.env.local`, `.venv/`, `node_modules/`, `.next/`, `build/`, or local SQLite database files.
- Always commit `package-lock.json`, `pubspec.lock`, and frozen `requirements.txt` files when dependencies change.
