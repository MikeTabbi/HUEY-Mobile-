# HUEY Mobile — Product Requirements Document

**Version:** 2.0
**Date:** April 22, 2026
**Owner:** Michael "Mike" — TabbiTech
**Status:** Draft
**Supersedes:** HUEY v1 PRD (workforce + community service scope)

---

## 1. Executive Summary

HUEY Mobile is a Connecteam-style workforce management app for Delaware State University. It pairs a department-scoped team platform with a clock-in / clock-out time tracking core, ad-hoc open shifts, a directory, and one-way announcements.

v2 is a pivot from the original HUEY v1 scope. v1 bundled workforce management with community service tracking; v2 focuses on workforce only, with community service tracking spun off into a separate future TabbiTech product. The existing v1 backend (FastAPI, PostgreSQL, Redis, MinIO, Celery, Nginx), auth module, and security architecture carry forward unchanged.

The app ships iOS-first via TestFlight, with Android following in v1.1. Both platforms share a React Native + Expo codebase. This is a portfolio project — it is not deployed by DSU IT, and no formal DSU sponsorship exists at the time of writing. Documents are nevertheless written to a production-grade standard so that future adoption (if pursued) has a clean handoff path.

This document pairs with the [Technical Design v3](./tech-design.md) and [UI/UX Design v2](./uiux-design.md).

---

## 2. Background & Context

### 2.1 What changed from v1

HUEY v1 was framed as "DSU workforce management + community service tracking." Feature work focused on the auth module, infrastructure setup, and four planning documents (PRD, Tech Design v2, UI/UX Design, Security Architecture v2). The backend scaffold — Docker Compose orchestration, PostgreSQL 16, Redis 7, MinIO, Celery, Nginx, and an RS256 JWT auth flow with token rotation and SHA-256 refresh-token hashing — is complete and tested.

v1 never shipped user-facing features beyond auth. The planned schedule API, department CRUD, and employee management endpoints were not implemented.

v2 reframes the product around the Connecteam paradigm: **HUEY is a platform for teams at DSU**, where a team maps to a department (IT, Marketing, Athletics, Facilities, Student Affairs, and so on). The workforce use case stays; the community service module becomes a separate product.

### 2.2 Why pivot

Two reasons drove the scope change:

1. **Product clarity.** "Workforce management plus community service" was two products in a trench coat. Positioning was muddy. Splitting them gives each a clear identity and a clear pitch.
2. **Addressable surface.** Any DSU department with student workers (and there are many) is a potential HUEY team. Community service is narrower — it applies to students with a service requirement, not to departments. The team-platform framing scales.

### 2.3 Relationship to the community service app

The community service tracker will ship as a sibling TabbiTech product. Both apps are expected to eventually share identity (one DSU student, one login across both apps). For v1 of HUEY, that integration is out of scope; the Technical Design notes the future hook.

---

## 3. Product Vision

HUEY is the coordination surface for a DSU department's workforce. A department has members (student workers, staff, faculty in coordinating roles) and supervisors. The app's core loop is:

1. Members **clock in and out** during their shifts; hours are logged for supervisor approval and eventual payroll handoff.
2. Supervisors **post ad-hoc open shifts** when extra coverage is needed; members claim them.
3. Supervisors **post announcements** when information needs to reach the team (meeting moved, lab closed, event tonight).
4. Members see their **dashboard** — current clock state, this week's hours, available open shifts, recent announcements — in one place.

HUEY is intentionally **not** a general-purpose team chat app, a learning management system, or a student engagement platform. It does one thing: coordinate the work of a DSU department's workforce.

### 3.1 Why HUEY is shaped differently from Connecteam, Deputy, or When I Work

Commercial workforce platforms assume a rigid shift model: managers build weekly schedules in advance, workers receive assigned shifts, and the product revolves around the pre-built schedule. This assumption fails for DSU student workers.

Campus student jobs run on **flexible self-managed time** within loose supervisor-defined windows. A student worker "works Mondays, Wednesdays, and Fridays between class and 5 pm" — not "works the Monday 2:00–5:00 pm shift." Forcing rigid shifts onto this reality creates administrative overhead that neither students nor supervisors want.

HUEY inverts the model: **clock-in is primary, scheduling is secondary**. Members log the hours they actually worked. Open shifts exist only for ad-hoc coverage outside normal rhythms (a one-off event, a sick-call, an unusual need). Supervisors never build full weekly schedules. Hours are approved after the fact for payroll, not committed to in advance.

---

## 4. Problem Statement

DSU departments coordinate student workers today through a fragmented collection of tools:

- **GroupMe** for messaging, where announcements are buried under banter
- **Email** for formal communication that students rarely read
- **Excel spreadsheets** for timesheets, passed around and often mis-versioned
- **Paper sign-in sheets** in some offices, lost or illegible
- **In-person conversations** for shift coverage requests
- **Payroll forms** filled out retroactively from student memory

This fragmentation produces predictable failures: forgotten hours, missed announcements, late coverage, disputed timesheets, and supervisors spending several hours per pay period reconciling records.

HUEY consolidates the essential coordination surface into one mobile app, focused tightly on the realities of campus student-worker employment.

---

## 5. Target Users & Personas

### 5.1 Primary: Member (student worker)

*Example:* Jasmine, a sophomore majoring in Biology, works 12 hours per week at the IT Help Desk.

- Works around her class schedule — Mon/Wed 1–4 pm, Fri 2–5 pm, extra hours during midterms
- Carries an iPhone; the app lives on her home screen
- Needs to clock in and out reliably, including in the basement IT office where signal is spotty
- Wants to see, at a glance, how many hours she's worked this pay period
- Occasionally wants extra hours — checks the app when she hears about Homecoming coverage
- Does not read email; may or may not read GroupMe

**Pain points today:** forgets to log hours on the paper sheet, misses shift-coverage requests buried in chat, disputes with payroll at the end of the pay period.

### 5.2 Secondary: Supervisor

*Example:* David, a full-time IT staff member who also oversees ten student workers at the Help Desk.

- Works weekdays; manages student workers as one part of his role
- Needs to approve hours for payroll every pay period
- Occasionally posts ad-hoc coverage needs ("front desk Saturday morning")
- Communicates with the team about policies, schedule changes, events
- Prefers to handle approvals on his phone during downtime rather than at a desk

**Pain points today:** reconciling paper and GroupMe timesheets, tracking who worked when, chasing students to clarify hours, repeating announcements that weren't seen the first time.

### 5.3 Tertiary: Department Admin

*Example:* The head of the IT Help Desk, who may or may not be the same person as the supervisor. In small departments (3–5 members) the admin and supervisor are the same person.

- Full admin rights — manage department settings, add/remove members, configure geofencing
- All supervisor capabilities
- Rare day-to-day user; touches the app mostly for setup and exceptions

---

## 6. Use Cases & User Stories

### 6.1 Member

- As a member, I want to clock in with one tap so I don't forget to log my hours.
- As a member, I want to clock in even when my building has no signal so my hours aren't lost.
- As a member, I want to see this week's and this pay period's hours on one screen.
- As a member, I want to see open shifts posted by my supervisor so I can pick up extra hours.
- As a member, I want to claim an open shift and know instantly whether I got it.
- As a member, I want to see announcements from my supervisor without digging through chat.
- As a member, I want to find a coworker's contact info quickly.

### 6.2 Supervisor

- As a supervisor, I want to review and approve my team's hours at the end of each week.
- As a supervisor, I want to edit an obviously wrong hour entry (e.g., missing clock-out) with a note.
- As a supervisor, I want to reject a suspicious entry and tell the member why.
- As a supervisor, I want to post an open shift for a specific date, time, and role.
- As a supervisor, I want to cancel an open shift if the need goes away and it hasn't been claimed yet.
- As a supervisor, I want to post an announcement and know my team will see it.
- As a supervisor, I want to see a count of pending approvals at a glance when I open the app.

### 6.3 Admin

- As a department admin, I want to enable or disable geofencing for clock-ins.
- As a department admin, I want to define the geofence polygon for my department.
- As a department admin, I want to add and remove members.
- As a department admin, I want to promote a member to supervisor.
- As a department admin, I want to view department-wide hour reports.

---

## 7. Features (MVP v1)

Five features. Every feature below ships in v1; everything else is explicitly out of scope (see §8).

### 7.1 Time Clock

**Purpose.** Log hours worked. Core product loop.

**Interactions.**
- Tap "Clock In" on the dashboard → starts an active session.
- Tap "Clock Out" on the dashboard → closes the session, creates a time entry.
- Time entries have a status: `pending` → `approved` | `edited` | `rejected`.

**Behavior.**
- A member can have at most one active session at a time. If the member tries to clock in while already clocked in, the action is a no-op (the button is labeled "Clock Out" in that state anyway — the UI enforces the invariant first).
- If the department has geofencing enabled, the client captures the device's location on clock-in and clock-out and submits it. The server validates against the department's geofence polygon. On violation, the clock event is rejected and the UI shows a clear error.
- If the device is offline, the clock event is written to local SQLite with a client-generated event ID and queued for sync. The UI reflects the clocked-in / clocked-out state immediately. When the network returns, the event syncs. Sync is idempotent via the client event ID.

**Acceptance criteria.**
- Member can clock in and out; the dashboard state updates within 200 ms of the tap.
- An active session displays elapsed time, updated every second.
- Duplicate clock-in attempts while already clocked in are impossible from the UI.
- Geofence violations display the reason ("You must be on campus to clock in") and do not create a time entry.
- Offline clock events sync within 10 seconds of network recovery, with zero duplicates across any number of offline/online cycles.
- Time entries reach the supervisor's "Pending Approvals" queue within 5 seconds of being created (whether via online or synced-offline path).

### 7.2 Open Shifts

**Purpose.** Fill ad-hoc coverage gaps that fall outside normal rhythms. Not a scheduling system.

**Interactions.**
- Supervisor posts an open shift (date, start time, end time, role, optional notes).
- Members see available open shifts on their dashboard and in a dedicated list view.
- Member taps "Claim" on a shift → the shift is assigned to them (or a clear error if already claimed).

**Behavior.**
- Claiming is race-safe. The backend performs an atomic `UPDATE … WHERE status = 'open'` with row-level locking. Only one member wins a contested shift.
- A claimed shift appears in the member's "My Shifts" list and the supervisor's department view.
- Supervisors can cancel an open shift **only** while it is still unclaimed. Once claimed, cancellation requires communication outside the app (this is a product choice — claimed shifts have social meaning and shouldn't evaporate silently).
- A claimed shift does not automatically create a time entry. The member still has to clock in during the window. This is deliberate: open shifts are informational, clock events are authoritative.

**Acceptance criteria.**
- Under concurrent claim attempts (simulated in testing with 10 simultaneous requests), exactly one succeeds. The rest receive a clear "already claimed" response.
- Cancellation is blocked on claimed shifts with a clear error.
- Claimed shifts reflect on both member and supervisor views within 3 seconds.

### 7.3 Directory

**Purpose.** Find coworkers. Humanize the team.

**Content per member:** name, role (member / supervisor / admin), profile photo (optional), phone (optional), email.

**Behavior.**
- A department's members can see only each other. No cross-department visibility in v1.
- The directory is searchable by name.
- Tapping a member opens a profile card with the same fields plus quick actions (call, text, email — invoking the device's native apps).

**Acceptance criteria.**
- Directory loads within 1 second on a typical mobile connection.
- Search filters results on each keystroke.
- Profile fields: name, phone, profile photo are self-editable by the owning member. Email and role are admin-only.

### 7.4 Announcements

**Purpose.** One-way communication from leaders to members. Fills the gap left by not building chat in v1.

**Interactions.**
- Supervisor or admin composes an announcement (title, body, optional priority flag, optional pin).
- All department members receive a push notification.
- Announcements display in a list, newest first, with pinned announcements always on top.

**Behavior.**
- Read state is tracked per user. A member who opens the announcement marks it read.
- Leaders can edit or delete their own announcements. Admins can edit or delete any announcement in their department.
- High-priority announcements get a colored bar and slightly elevated styling. Pinned announcements stay on top regardless of age.

**Acceptance criteria.**
- A new announcement triggers a push notification within 30 seconds.
- The unread count on the dashboard updates within 2 seconds of opening an announcement.
- Only the author (or admin) can edit or delete an announcement.

### 7.5 Dashboard

**Purpose.** Personalized home screen. The first thing a user sees every time the app opens.

**Layout (top to bottom):**
1. Greeting + department label ("Good morning, Mike · IT Help Desk")
2. **Clock Card** — large, central. Current state (clocked in / out), elapsed time if active, primary action button.
3. **Hours summary** — this week and this pay period, compact.
4. **Open Shifts** — 1–2 tile preview of available shifts; tap to see the full list.
5. **Recent Announcements** — latest 2, with unread indicators; tap to see all.
6. **Quick Actions** row — Directory, My Hours, Profile.

**Supervisor variant.** Same dashboard plus a **Pending Approvals** tile at the very top showing the count of unreviewed time entries. Tap to open the approvals flow.

**Admin variant.** Supervisor dashboard plus a **Department Settings** quick action.

**Acceptance criteria.**
- Dashboard renders in under 1 second on a typical connection.
- All tiles show useful information in their default state; empty states are designed (no generic "nothing here" fallback).
- The clock card's primary action is tappable from anywhere in the lower third of the screen (thumb-reach optimized).

---

## 8. Out of Scope (v1)

The following features are explicitly **not** in v1. Some are on the v1.1 or v2 roadmap; others are permanently out.

### 8.1 On the roadmap

- Chat / direct messaging (v2 — build vs. buy decision deferred)
- Training / courses module (v2)
- Knowledge base (v2)
- Events module (v2)
- Surveys (v2)
- Web admin dashboard (v2 — only required once scheduling features grow)
- Break tracking within a shift (v1.1)
- Time entry photo capture (v1.1)
- Shift swap requests (v2 — only meaningful if admin-assigned shifts are added)
- Availability submission (v2 — only meaningful if admin-built schedules are added)
- Multi-department membership per user (v2)
- Rich announcement content (images, formatted text) (v1.1)
- Dark mode (v1.1)
- Microsoft Entra SSO (v2)
- Banner / payroll integration (v2+)

### 8.2 Permanently out

- Community service tracking (moved to a separate product)
- Social feed / "likes" / reactions (not aligned with product focus)
- Gamification (not aligned with product focus)
- Time-off requests and PTO tracking (not relevant to student workers)

---

## 9. Non-Goals

- HUEY is not a replacement for DSU's SIS, LMS, or HR systems.
- HUEY does not attempt to be a general communication tool. GroupMe, iMessage, and email continue to exist for their purposes.
- HUEY does not enforce DSU employment policy. It provides data; supervisors and HR apply policy.

---

## 10. Success Metrics

Given the portfolio context, success is measured by what the product demonstrates rather than post-launch adoption. The metrics below define "done" for v1.

### 10.1 Technical

- Offline time clock is reliable: in a 50-run test matrix of online → offline → online transitions, zero duplicate time entries and zero lost clock events.
- API p95 latency under 300 ms for all read endpoints and under 500 ms for write endpoints, on a modest VPS.
- Push notification delivery: 95% of announcements reach devices within 30 seconds.

### 10.2 UX

- A brand-new member can register, join a department, and clock in for the first time in under 2 minutes.
- The app launches to a usable dashboard in under 1.5 seconds on a 2-year-old iPhone on a typical campus connection.

### 10.3 Portfolio

- A hiring manager unfamiliar with the project can read the repo README and the three planning docs, and understand the product and architecture in under 15 minutes.
- The codebase is lint-clean and tests pass in CI.
- The architecture is extensible: adding a new feature (hypothetical: events) does not require restructuring.

### 10.4 DSU readiness (future)

- The docs and codebase reflect FERPA-aligned practices — data scoped to department, audit logging on sensitive actions, no cross-department leakage — without being legally certified.

---

## 11. Roadmap

### v1 — MVP (iOS via TestFlight)
Time Clock · Open Shifts · Directory · Announcements · Dashboard · supervisor approval flow · offline time clock · department-scoped geofence toggle.

### v1.1 — Platform parity and enrichment
Android launch via Google Play internal track. Dark mode. Break tracking within a shift. Time entry notes. Rich announcement content. Supervisor CSV export of approved hours.

### v1.2 — Reporting and tooling
Supervisor reports (weekly, pay period, per-member summaries). Admin audit log viewer. Member profile enrichment. Push notification preferences per feature.

### v2 — Platform features
Microsoft Entra SSO. Multi-department membership. Web admin dashboard (React + Vite) for heavy reporting and future schedule-building tooling. Chat / DMs (build vs. buy revisited). Training module. Shared identity with the community service app.

---

## 12. Assumptions

- DSU uses Microsoft Entra (Azure AD) for institutional identity. v2 SSO plans assume this remains true.
- Student workers use iOS and Android phones — no web mobile experience is required.
- Supervisors are willing to approve hours on mobile. If not, the web admin becomes a v1.1 or v2 priority.
- Department membership is relatively stable — a user doesn't switch departments weekly. (The architecture allows membership changes; it's just not optimized for high-churn scenarios.)
- A single US Eastern timezone is acceptable for v1. DSU is in Dover, DE; all times are stored UTC and displayed America/New_York.

---

## 13. Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Offline sync bugs create duplicate time entries | Medium | High | Client event ID + unique constraint + idempotent inserts; integration tests for online/offline transitions |
| Supervisors find mobile approval flow too slow for large teams | Medium | Medium | v1.1 web admin; batch approval in mobile UI (approve next, approve all) |
| Geofencing creates friction (false negatives from bad GPS) | Medium | Medium | Make geofencing optional per department; surface clear errors; allow supervisor override via edit |
| Push notification fatigue drives users to disable notifications | Low | Medium | Limit to high-signal events in v1; per-feature preferences in v1.2 |
| DSU IT never adopts the app | High | Low (portfolio context) | Docs written to be DSU-ready; portfolio value is independent of adoption |
| Scope creep: one more feature keeps getting added to v1 | High | High | This document is the scope. Changes go through explicit revision (PRD v2.1, v2.2). |

---

## 14. Open Questions

- Does "HUEY" stay as the product name through v2, or does the Connecteam-style pivot warrant a rebrand?
- What is the name of the sibling community service app? (Needed for the shared-identity story in v2.)
- What's the supervisor's tolerance for approving hours on mobile — will they push back and request a web admin in v1?
- Timezone: does any DSU department operate across multiple timezones? (Edge case for remote work or satellite campuses.)
- Profile photos: mandatory, optional, or prohibited? (Optional in v1 as designed.)

---

## 15. Glossary

- **Member** — a student worker, staff member, or faculty member who works within a department.
- **Supervisor** — a member elevated with approval and posting permissions.
- **Admin** — a member with full department configuration permissions.
- **Time entry** — a record of a clock-in and clock-out pair.
- **Open shift** — an ad-hoc coverage need posted by a supervisor, claimable by a member.
- **Announcement** — a one-way message from a supervisor or admin to all department members.
- **Geofence** — a polygon defined by a department admin that bounds where clock-ins are valid.
- **Department** — the atomic unit of HUEY. Each department has its own members, time entries, open shifts, and announcements.

---

## 16. Version History

| Version | Date | Author | Notes |
|---------|------|--------|-------|
| 1.0 | Spring 2026 | Mike | Original HUEY: workforce + community service |
| 2.0 | April 22, 2026 | Mike | Pivot to Connecteam-style team platform; community service spun off |

---

## 17. Related Documents

- [Technical Design v3](./tech-design.md)
- [UI/UX Design v2](./uiux-design.md)
- [README](./README.md)

---

*HUEY Mobile is an independent TabbiTech project. It is not an official Delaware State University product and is not affiliated with, endorsed by, or sponsored by the university.*
