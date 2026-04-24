# HUEY Mobile

A Connecteam-style workforce management app for Delaware State University. Each DSU department is a team with its own clock-in/out, open shifts, directory, and announcements.

Built by [TabbiTech](https://github.com/MikeTabbi).

---

## Status

**v2.0 — planning complete, implementation pending.** This repo holds the design and planning docs for v1 (MVP). Code lands next.

---

## Planning docs

| Document | Purpose |
|----------|---------|
| [PRD.md](./PRD.md) | Product vision, users, features, roadmap |
| [tech-design.md](./tech-design.md) | Architecture, data model, APIs, offline sync, security |
| [uiux-design.md](./uiux-design.md) | Design tokens, components, user flows, accessibility |

PDF exports will be generated from the markdown sources into `./exports/` at release time.

---

## TL;DR

**What it is.** A mobile app that lets a DSU department — IT, Marketing, Athletics, Facilities, Student Affairs, whatever — coordinate its student workers in one place. Clock in and out, see your hours, pick up extra shifts when posted, read announcements from your supervisor, find a coworker in the directory.

**Who it's for.** Student workers (members), their supervisors, and department admins. One user belongs to one department in v1.

**Why.** Today, departments coordinate through a messy mix of GroupMe, email, Excel sheets, and paper sign-in sheets. Hours go missing, announcements get buried, and supervisors spend hours per pay period reconciling timesheets. HUEY consolidates the essential workflow into one app shaped around how DSU student work actually happens — flexible self-managed time, not rigid pre-assigned shifts.

**What's in v1.**
1. **Time clock** — clock in/out with optional per-department geofencing; offline-capable with local queue + sync.
2. **Open shifts** — supervisors post ad-hoc coverage needs; members claim them race-safe.
3. **Directory** — department roster with contact info.
4. **Announcements** — one-way supervisor → member broadcasts with push notifications.
5. **Dashboard** — personalized home surface tying the above together.

**What's not in v1.** Chat / DMs, training, knowledge base, web admin dashboard, rigid schedule building, SSO, Android. All tracked in the [PRD roadmap](./PRD.md#11-roadmap).

---

## Architecture at a glance

- **Mobile:** React Native + Expo (iOS first via TestFlight; Android in v1.1)
- **Backend:** FastAPI + PostgreSQL 16 + Redis 7 + MinIO + Celery + Nginx, Docker Compose
- **Auth:** RS256 JWT, Argon2id passwords, refresh-token rotation with SHA-256 hashing at rest (carries forward from HUEY v1)
- **Offline:** time clock writes to local SQLite with client event IDs, syncs idempotently on reconnect
- **Admin surface:** mobile-only in v1 (no web dashboard)

Full details in [tech-design.md](./tech-design.md).

---

## Brand

Three-color palette from the DSU logo:
- **Hornet Blue** (primary) — `#00587A` (approximate; verify against official brand guide)
- **Red** (secondary) — `#CE1126`
- **Columbia Blue** (accent) — `#9BCBEB`

Full token set, component library, and accessibility spec in [uiux-design.md](./uiux-design.md).

---

## Disclaimer

HUEY Mobile is an independent [TabbiTech](https://github.com/MikeTabbi) project. It is **not** an official Delaware State University product, is not affiliated with or endorsed by the university, and is not deployed under DSU's IT architecture at this time. DSU branding elements (colors, logo reference) are used for portfolio purposes only and should be verified against DSU's official brand guide before any public release.

---

## Contact

Mike — [@MikeTabbi](https://github.com/MikeTabbi)
