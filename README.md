# HUEY Mobile

A Connecteam-style workforce management app for Delaware State University, built with React Native + Expo and a FastAPI backend. Each DSU department operates as its own team with clock-in/out, open shifts, a directory, and announcements.

Built by [TabbiTech](https://github.com/MikeTabbi).

> **Status:** v2.0 planning complete. Implementation starts next. This repo currently holds the design and planning docs; code lands in the next commit wave.

---

## Docs

All planning lives in [`./docs/`](./docs/).

- **[Product Requirements (PRD v2)](./docs/PRD.md)** — vision, users, features, roadmap, success metrics
- **[Technical Design v3](./docs/tech-design.md)** — architecture, data model, APIs, offline sync, security
- **[UI/UX Design v2](./docs/uiux-design.md)** — tokens, component library, user flows, accessibility
- **[Docs README](./docs/README.md)** — deeper overview and quick nav

PDF exports will be generated from the markdown sources at release time.

---

## TL;DR

**What it is.** A mobile app that lets a DSU department coordinate its student workers in one place — clock in/out, see hours, pick up extra shifts, read announcements, find coworkers.

**What's in v1.** Time clock (offline-capable, optional geofencing), open shifts (ad-hoc, race-safe claim), directory, announcements, dashboard. iOS first. Supervisor approval workflow for hours.

**What's not in v1.** Chat/DMs, training, knowledge base, web admin, rigid scheduling, SSO, Android (Android ships in v1.1).

**Stack.** React Native + Expo on the client. FastAPI + PostgreSQL 16 + Redis 7 + MinIO + Celery + Nginx on the backend, orchestrated via Docker Compose. RS256 JWT auth with refresh-token rotation.

---

## Disclaimer

HUEY Mobile is an independent TabbiTech project. It is **not** an official Delaware State University product, is not affiliated with or endorsed by the university, and is not currently deployed under DSU's IT architecture. DSU branding elements are used for portfolio purposes only.
