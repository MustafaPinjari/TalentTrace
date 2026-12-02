# Coding Standards

## General Principles

1. **Framework Conventions First:** Use official CLI generators (`create-next-app`, `flutter create` / `flutter pub add`, `django-admin`, `manage.py`) rather than custom boilerplate.
2. **Environment-Driven Config:** Never hardcode secrets, database passwords, or API hosts in source code.
3. **Clear Boundaries:** Keep persistence logic in `services/core-api`, LangGraph reasoning in `services/agent-api`, and UI state in `apps/web` / `apps/mobile`.

## Stack-Specific Conventions

- **Next.js (`apps/web`):** TypeScript strict mode, App Router server components by default, modular `components/`, `features/`, `services/`, and `eslint` clean (`npm run lint`).
- **Flutter (`apps/mobile`):** Riverpod providers, Dio client instances, GoRouter declarative routes, `flutter_lints` clean (`flutter analyze`).
- **Django (`services/core-api`):** Thin views/serializers, explicit DRF `Spectacular` schemas, UUID primary keys on core identity models, `manage.py check` clean.
- **FastAPI + LangGraph (`services/agent-api`):** Typed `TypedDict` graph state, Pydantic v2 schemas, pure node modules under `app/agents/`, single compiled `StateGraph` under `app/graphs/`.
