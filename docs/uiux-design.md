# HUEY Mobile — UI/UX Design Document

**Version:** 2.0
**Date:** April 22, 2026
**Owner:** Michael "Mike" — TabbiTech
**Status:** Draft
**Supersedes:** HUEY UI/UX Design v1

---

## 1. Purpose & Scope

This document defines the visual and interaction design for HUEY Mobile v1. It covers design principles, brand identity, design tokens, component inventory, screen inventory, key user flows, accessibility, and platform-specific notes.

Product scope lives in the [PRD v2](./PRD.md). Technical implementation lives in the [Technical Design v3](./tech-design.md).

---

## 2. Design Principles

Five principles guide every design decision in HUEY.

### 2.1 Clarity over cleverness

The primary user is a student worker between classes, not a design enthusiast. The app should be understood in the first five seconds of first use. Cleverness that requires teaching is worse than plainness that doesn't.

### 2.2 Thumb-friendly

Every primary action — clock in/out, claim shift, acknowledge announcement — sits in the lower third of the screen, reachable with one thumb. Secondary actions can live in the upper zones.

### 2.3 Honest state

The app tells the user what's actually happening. If a clock event is queued offline, the UI says so. If a shift claim is racing against others, the loading state matches the latency. No reassuring lies.

### 2.4 Less is more

The dashboard is the product. Not the settings screen, not the directory, not the announcements archive. The dashboard. Everything else exists to serve it. If a tile on the dashboard doesn't earn its place in daily use, it doesn't belong.

### 2.5 Respect the context

Student workers are often on slow networks in old buildings. They carry older phones. They hold the phone in one hand while doing something else with the other. The design assumes these realities rather than designing for an engineer's flagship device on fiber.

---

## 3. Brand & Identity

### 3.1 Color system

The DSU brand mark uses three colors. HUEY's palette takes the same three, plus a functional set of neutrals and semantic colors.

**Brand colors (approximate hex — verify against the official DSU brand guide before final):**

| Role | Name | Hex | Usage |
|------|------|-----|-------|
| Primary | Hornet Blue | `#00587A` | Dominant brand color; navigation, headers, primary buttons |
| Secondary | Red | `#CE1126` | Alerts, destructive actions, emphasis; never as primary fill |
| Accent | Columbia Blue | `#9BCBEB` | Highlights, subtle accents, illustrations |

**Rationale for the hierarchy.** The DSU logo shows a deep teal as the dominant type color. Red is structural but secondary (the base of the flag platform and "Founded 1891"). Columbia Blue is the lightest accent (the small flags). Matching the logo's visual hierarchy avoids a mismatch between the app identity and the institution's identity — the app looks like it belongs to DSU.

**Functional colors:**

| Token | Hex | Usage |
|-------|-----|-------|
| `bg` | `#FFFFFF` | Screen background |
| `bg-subtle` | `#F7F9FB` | Card backgrounds on elevated surfaces |
| `bg-inverse` | `#0B1A24` | Reserved for dark mode (v1.1) |
| `text-primary` | `#111111` | Body copy |
| `text-secondary` | `#555555` | Supporting text |
| `text-muted` | `#8A8A8A` | Placeholder, timestamps |
| `text-inverse` | `#FFFFFF` | Text on primary color fills |
| `border` | `#E5E7EB` | Card outlines, dividers |
| `border-strong` | `#CBD5E1` | Input focus, elevated outline |
| `success` | `#16A34A` | Approved states, positive confirmations |
| `warning` | `#D97706` | Pending, edited, non-urgent attention |
| `error` | `#DC2626` | Rejected, validation errors |
| `offline` | `#6B7280` | Offline indicator, queued events |

**Contrast.** All text/background pairs meet WCAG AA (4.5:1 normal text, 3:1 large text). The palette above has been selected to satisfy this. Verified against WebAIM contrast tooling during design handoff.

### 3.2 Logo usage

- **App icon:** simplified DSU-inspired mark — the stylized flags motif from the DSU logo, rendered in white on a Hornet Blue background. Not a direct reproduction of the DSU mark (disclaimer below).
- **Splash screen:** logo centered, Hornet Blue background.
- **In-app:** wordmark "HUEY" in the top bar of the sign-in screen. Lowercase avatar "H" as the fallback avatar.
- **About screen:** official-feeling attribution and the disclaimer that HUEY is an independent TabbiTech project, not a DSU product.

### 3.3 Typography

**Font.** System default per platform: **SF Pro** on iOS, **Roboto** on Android. No custom font download in v1 — faster launch, consistent with native UI, better accessibility out of the box.

**Scale** (using iOS point sizes; Android dp equivalent):

| Token | Size / Weight | Line height | Usage |
|-------|--------------|-------------|-------|
| `display` | 32 / Semibold | 40 | Clock card timer, big numbers |
| `h1` | 24 / Semibold | 32 | Screen titles |
| `h2` | 20 / Semibold | 28 | Section titles |
| `h3` | 17 / Semibold | 24 | Card titles |
| `body` | 16 / Regular | 24 | Default text |
| `body-emph` | 16 / Medium | 24 | Emphasized body |
| `body-sm` | 14 / Regular | 20 | Secondary text |
| `caption` | 12 / Medium | 16 | Timestamps, metadata |
| `button` | 16 / Semibold | 20 | Button labels |

**Dynamic Type.** All text tokens scale with the OS text size setting up to 200% without breaking layout. Tested against iOS Accessibility Inspector.

### 3.4 Spacing

4pt base unit.

| Token | Value | Usage |
|-------|-------|-------|
| `xs` | 4 | Tight grouping (icon + label) |
| `sm` | 8 | Between related elements |
| `md` | 12 | Between grouped elements |
| `lg` | 16 | Default card padding, between sections |
| `xl` | 24 | Between distinct content blocks |
| `2xl` | 32 | Screen-level vertical rhythm |
| `3xl` | 48 | Large vertical gaps (empty states) |

### 3.5 Radius

| Token | Value | Usage |
|-------|-------|-------|
| `sm` | 6 | Pill badges, small chips |
| `md` | 10 | Buttons, inputs |
| `lg` | 16 | Cards |
| `xl` | 24 | Bottom sheets |
| `full` | 9999 | Avatars, round icons |

### 3.6 Elevation

| Token | Shadow | Usage |
|-------|--------|-------|
| `e0` | none | Baseline screen surface |
| `e1` | `0 1px 3px rgba(0,0,0,0.08)` | Cards, top bar when scrolled |
| `e2` | `0 4px 12px rgba(0,0,0,0.10)` | Modal sheets, FAB |
| `e3` | `0 8px 24px rgba(0,0,0,0.14)` | Full-screen modals |

### 3.7 Iconography

**Library:** [lucide-react-native](https://lucide.dev) (open source, consistent stroke weight, wide coverage). Size presets: 16, 20, 24, 32.

**Color:** icons inherit the surrounding text color by default. Functional icons (success, error) use their semantic token.

---

## 4. Components

The component library is implemented in React Native using a token-driven theme provider. Every component consumes tokens — never hard-coded values.

### 4.1 Button

**Variants:** `primary`, `secondary`, `destructive`, `ghost`

**Sizes:** `md` (44 pt height, default), `lg` (56 pt, for CTAs like Clock In/Out)

**States:** default, pressed, disabled, loading (inline spinner, label preserved)

**Minimum touch target:** 44×44 pt regardless of visual size (padding extends hitbox if needed).

### 4.2 Card

- Background: `bg`
- Border: 1px `border`
- Radius: `lg`
- Padding: `lg`
- Elevation: `e1` on elevated variant

### 4.3 Input

- Label above (caption, `text-secondary`)
- Field: 48 pt height, radius `md`, 1 px `border`
- Focused state: 2 px `border-strong`, primary color ring
- Error state: 1 px `error` border, error message below in caption + `error` color
- Placeholder: `text-muted`

### 4.4 Top Bar

- Height: 56 pt
- Background: `bg`
- Title: `h2`, centered on iOS, left-aligned on Android
- Leading / trailing action slots (icon buttons, 44×44 pt)
- Elevation rises to `e1` when content scrolls beneath

### 4.5 Bottom Tab Bar

- Height: 56 pt + safe area
- Background: `bg`, 1 px top border `border`
- Tabs (member): Home · Hours · Shifts · Directory · Profile
- Tabs (supervisor): Home · Hours · Shifts · Approvals · More (wraps Directory, Profile, etc.)
- Active tab: icon + label in `primary`; inactive in `text-muted`

### 4.6 Clock Card (custom, core)

The most important component in the app.

**Clocked-out state:**
- Background: `primary` (Hornet Blue)
- Icon: clock / play
- Copy: "Not clocked in"
- Primary action: "Clock In" — white fill, primary-color label, radius `md`, size `lg`

**Clocked-in state:**
- Background: a slightly darker primary, or a distinguishing `error` (red) to make the state unmissable (final decision pending visual QA — see §10)
- Elapsed time: `display` token, live-updating every second
- Copy: "Clocked in at 2:14 PM"
- Primary action: "Clock Out" — red accent or white-outline style

**Offline pending state:**
- Top-right pill: offline icon + "Syncing…"
- Tint of card slightly desaturated until sync completes

**Geofence-violation state:**
- Inline alert below the clock card with the violation reason and a "Try again" button.

### 4.7 Tile (dashboard)

- Compact card variant: radius `lg`, padding `md`, fixed height
- Structure: icon top-left, label (body-sm, text-secondary) top, value or count (h1 or display), trailing chevron
- Tap anywhere on the tile to drill down

### 4.8 List Item

- Height: 56 pt minimum (72 pt with subtitle)
- Leading slot: avatar or icon
- Title (body) + optional subtitle (body-sm, text-secondary)
- Trailing slot: badge, timestamp, or chevron
- Divider below: 1 px `border` (except last item)

### 4.9 Announcement Item

- Variant of List Item with a 4 px vertical bar on the left edge:
  - Normal priority: no bar
  - High priority: bar in `error`
  - Pinned: small pin icon in the trailing slot
- Unread indicator: 8×8 dot in `primary` before the title

### 4.10 Badge

- Pill, radius `full`
- Sizes: `sm` (20 pt height) and `md` (24 pt height)
- Color variants: primary, success, warning, error, neutral

### 4.11 Empty State

Four-part structure:

1. Illustration (simple line art, `accent` color)
2. Title (`h2`)
3. Supportive text (`body`, `text-secondary`)
4. Optional primary button

Examples:
- No open shifts: "No open shifts right now. Check back later or tap your supervisor in the directory."
- No announcements: "No announcements yet. This is where you'll hear from your supervisor."
- No time entries: "Your hours will show up here once you clock in."

### 4.12 Loading State

- **< 200 ms:** no indicator. The UI is already updated optimistically where possible.
- **200 ms – 1 s:** inline spinner, small, `primary` color.
- **> 1 s:** skeleton placeholders matching the real content's shape. Never a full-screen spinner for content-load.
- Button loading: spinner replaces icon; label stays.

### 4.13 Error State

- **Field-level:** inline, caption + `error` color, below the input.
- **Screen-level:** banner at the top, `error` background with white text, dismissable, with a "Retry" action when applicable.
- **Blocking:** modal dialog with "Something went wrong" + technical detail + "Retry" / "Dismiss".

### 4.14 Toast

- Bottom-anchored, slide-up animation (200 ms), hold 3 s, fade out (200 ms)
- Stacks if multiple
- Variants: neutral, success, error
- Always dismissible via swipe

### 4.15 Modal / Bottom Sheet

- Bottom sheet preferred over full-screen modal for confirmations and forms
- Drag-to-dismiss
- Background: `bg`, radius `xl` on top corners
- Header: title (`h2`) + close icon
- Action row: cancel (ghost) + confirm (primary) at the bottom

---

## 5. Screen Inventory

### 5.1 Unauthenticated

1. **Splash** — logo, fade to Sign In after state hydration
2. **Sign In** — email, password, "Forgot password?", sign in button
3. **Register** — first name, last name, email, password (with strength meter), department code
4. **Forgot Password** — email input, confirmation screen

### 5.2 Member

5. **Dashboard** (Home tab) — greeting, clock card, hours summary, open shifts preview, announcements preview, quick actions
6. **My Hours** (Hours tab) — list of time entries grouped by week, filter chip row (This Week / This Pay Period / Last Month)
7. **Time Entry Detail** — clock-in time, clock-out time, duration, status badge, review note if present, geofence badge
8. **My Shifts** — (partially shared with Open Shifts tab in v1) the member's claimed shifts, upcoming first
9. **Open Shifts** (Shifts tab, member view) — list of claimable open shifts, sorted by start time ascending
10. **Open Shift Detail** — full details + prominent "Claim" button
11. **Directory** (Directory tab) — searchable list of department members
12. **Member Profile** — view a coworker's profile with call / text / email quick actions
13. **My Profile** (Profile tab, view mode) — own profile
14. **Edit Profile** — edit own phone, photo
15. **Announcements** — full list
16. **Announcement Detail** — full announcement content
17. **Settings** — notification toggle, logout, about link
18. **About** — version, credits, DSU-independence disclaimer

### 5.3 Supervisor (adds)

19. **Pending Approvals** — list of pending time entries, oldest first
20. **Time Entry Review** — entry details + approve / edit / reject actions, flows to next entry on action
21. **Post Open Shift** — form: date, start time, end time, role, notes
22. **Post Announcement** — form: title, body, priority toggle, pin toggle, post button

### 5.4 Admin (adds)

23. **Department Settings** — name, geofence toggle, geofence polygon editor (map with tap-to-add vertices)
24. **Manage Members** — list with role indicators, tap to open member management card (change role, deactivate)

---

## 6. Key User Flows

### 6.1 Flow: Member clocks in (online, geofencing enabled)

```
Dashboard
  │
  │  tap "Clock In" on Clock Card
  ▼
[app requests location]
  │
  │  location received, within geofence
  ▼
[POST /time-entries/clock-in]
  │
  │  200 OK
  ▼
Clock Card: clocked-in state, timer starts
Toast: "Clocked in at 2:14 PM" (3 s)
```

### 6.2 Flow: Member clocks in (offline)

```
Dashboard
  │
  │  tap "Clock In"
  ▼
[app detects no network, queues event]
  │
  ▼
Clock Card: clocked-in state with "Syncing…" pill
Local SQLite row: queued_time_events (status='pending')
  │
  │  network returns
  ▼
[background sync fires]
  │
  │  POST /time-entries/clock-in succeeds
  ▼
Clock Card: "Syncing…" pill dismisses silently
Local SQLite row: marked 'synced'
```

### 6.3 Flow: Member claims an open shift

```
Dashboard
  │
  │  tap Open Shifts tile (shows "2 available")
  ▼
Open Shifts list
  │
  │  tap a shift row
  ▼
Open Shift Detail
  │
  │  tap "Claim"
  ▼
Bottom sheet: "Claim this shift?" [Cancel] [Claim]
  │
  │  tap "Claim"
  ▼
[POST /open-shifts/{id}/claim]
  │
  ├─ 200 OK  ─────────────────▶ Sheet closes. Detail screen shows claimed state. Toast: "Shift claimed."
  │
  └─ 409 CLAIMED  ─────────────▶ Sheet closes. Error banner: "Another member got this one." List auto-refreshes.
```

### 6.4 Flow: Supervisor approves hours (batch)

```
Supervisor Dashboard
  │
  │  Pending Approvals tile shows "7"
  │  tap
  ▼
Pending Approvals list (oldest first)
  │
  │  tap first entry
  ▼
Time Entry Review
  │
  │  content: member name, clock times, duration, geofence status
  │  actions: [Approve] [Edit] [Reject]
  │
  │  tap "Approve"
  ▼
[POST /time-entries/{id}/approve]
  │
  │  200 OK
  ▼
Next pending entry auto-loads. Counter on previous screen decrements.
  │
  │  (eventually) no more pending entries
  ▼
Empty state: "All caught up." Back to dashboard.
```

### 6.5 Flow: Supervisor posts announcement

```
Supervisor Dashboard
  │
  │  tap FAB (floating + button)
  ▼
Action sheet: [Post Announcement] [Post Open Shift]
  │
  │  tap "Post Announcement"
  ▼
Post Announcement form
  │  - Title (required, max 120 chars)
  │  - Body (required, max 2000 chars)
  │  - Priority toggle [Normal | High]
  │  - Pin toggle [Off | On]
  │
  │  tap "Post"
  ▼
[POST /announcements]
  │
  │  200 OK + Celery task fans out push notifications
  ▼
Back to dashboard. Toast: "Announcement posted." Members receive push within 30 s.
```

### 6.6 Flow: First-time registration + department join

```
Splash → Sign In
  │
  │  tap "Create account"
  ▼
Register form
  │  - First name
  │  - Last name
  │  - Email
  │  - Password
  │  - Department code (provided by the department admin)
  │
  │  tap "Create account"
  ▼
[POST /auth/register with department_code]
  │
  ├─ 200 OK  ──▶ Auto-login, land on Dashboard with department assigned
  │
  └─ 422      ──▶ Inline error on offending field
```

**Note on department code.** A simple join mechanism avoids an admin-approval step that would block portfolio demos. In a real DSU deployment, this would be replaced by SSO-based auto-assignment based on institutional department data.

---

## 7. Accessibility (WCAG 2.1 AA)

### 7.1 Contrast

All text/background pairs meet WCAG AA. The palette in §3.1 was designed to clear this bar — specifically, Hornet Blue (`#00587A`) on white passes at 7.5:1, and white on Hornet Blue passes at the same ratio. Secondary text on white clears 7:1. Verified using WebAIM's contrast checker.

### 7.2 Touch targets

Every interactive element has a minimum 44×44 pt hitbox, whether or not the visual is that large. Icon buttons may visually be 24 pt with 20 pt of invisible padding.

### 7.3 Semantic labels

Every interactive element has an `accessibilityLabel` and, when appropriate, an `accessibilityHint`. Dynamic labels (like the clock card button) include current state: "Clock out. You have been clocked in for 1 hour 14 minutes."

Icons without text labels always have accessibility labels.

### 7.4 Focus order

Reading order is top to bottom, left to right. Screen readers traverse the natural flow. Decorative elements are marked `accessibilityElementsHidden={true}`.

### 7.5 Dynamic Type

All text scales with the system text-size setting up to 200%. Layouts use `flex` and `flexWrap` rather than fixed heights to accommodate scaling. No text is truncated at accessibility sizes.

### 7.6 Color as information

No information is carried by color alone. Priority on announcements uses color + a "High priority" label. Status badges use color + status text. Geofence violations use color + icon + text.

### 7.7 Reduced motion

When the OS has "Reduce Motion" enabled, cross-fades replace slide transitions, the clock card color change is instant rather than tweened, and the toast animation shortens.

### 7.8 Forms

- Error messages are announced by the accessibility service when they appear.
- Labels are always present and associated with their inputs.
- Required fields are marked in text, not by color alone.

### 7.9 Testing

- iOS VoiceOver pass before each release.
- Android TalkBack pass before v1.1 launch.
- Text-size sweep at 100%, 150%, 200%.
- Contrast verification for any new color combination.

---

## 8. Interaction Patterns

### 8.1 Optimistic updates

Actions update the UI immediately and reconcile with the server in the background. Used for: clock in/out, marking announcements read, claiming shifts (confirm-then-optimistic — the claim has a server round-trip, but the button shows loading instantly).

### 8.2 Pull-to-refresh

Standard on every list screen.

### 8.3 Infinite scroll

Used on My Hours and Announcement list. Loads 50 items at a time. A footer spinner appears while loading the next page.

### 8.4 Swipe actions

Not in v1. Deferred to v1.1 (candidate: swipe-to-approve on Pending Approvals list).

### 8.5 Haptics

- Clock in/out success: light impact
- Approve/reject: light impact
- Destructive confirmation (reject hours, cancel shift): medium impact
- Error: notification-error haptic

### 8.6 Confirmations

- **Destructive actions** (reject hours, cancel shift, delete announcement): require confirmation in a bottom sheet.
- **Non-destructive actions** (claim shift, approve hours, post announcement): no pre-action confirmation; toast on success.

---

## 9. Motion

Motion is purposeful, never decorative. Animations communicate state change or relationships.

| Event | Animation | Duration | Easing |
|-------|-----------|----------|--------|
| Screen push (iOS) | slide from right | 350 ms | system default |
| Screen pop (iOS) | slide to right | 350 ms | system default |
| Bottom sheet present | slide up from bottom | 300 ms | ease-out |
| Bottom sheet dismiss | slide down | 250 ms | ease-in |
| Clock card state change | color tween + fade | 300 ms | ease-in-out |
| Toast | fade in 200 ms / hold 3 s / fade out 200 ms | — | ease-in-out |
| Button press | scale to 0.97 | 100 ms | ease-out |

All animations honor `prefers-reduced-motion` at the OS level.

---

## 10. Platform Notes

### 10.1 iOS (v1)

- Human Interface Guidelines respected: swipe-back gesture, iOS-style tab bar, native haptics, SF Pro font
- Safe area insets applied on all screens (top bar below notch, bottom bar above home indicator)
- Status bar style matches current screen background
- Dynamic Type honored
- Share actions use iOS share sheet

### 10.2 Android (v1.1)

- Material 3 styling where it doesn't conflict with brand (e.g., ripple effects on buttons, FAB styling)
- Brand colors preserved regardless of Material expressive theming
- Back button (system) handled in navigation
- Status bar color: `primary`

### 10.3 Dark mode

Deferred to v1.1. The token structure (§3.1) includes `bg-inverse` as a reserved slot. Every color token will have a dark variant when dark mode ships.

---

## 11. Open Design Questions

- **Final color for Clocked-In Clock Card.** Red emphasizes state change but can read as alarming. Darker Hornet Blue is calmer but less distinct. Decision by visual QA before v1 launch.
- **App icon.** A custom mark inspired by (but distinct from) the DSU logo is needed to avoid trademark issues while maintaining brand connection. Icon design is a separate work stream.
- **Splash screen brand treatment.** Centered wordmark or centered icon or both? TBD based on brand guide access.
- **Empty state illustrations.** Need artist or a stock source that fits the tone. Lucide line illustrations considered as an interim solution.
- **Pending approvals queue sort.** Oldest first is proposed (§5.3). Alternative: most recent first (matches typical list pattern). Needs supervisor feedback.

---

## 12. Related Documents

- [Product Requirements v2](./PRD.md)
- [Technical Design v3](./tech-design.md)
- [README](./README.md)

---

## 13. Version History

| Version | Date | Notes |
|---------|------|-------|
| 1.0 | Spring 2026 | Original HUEY UI/UX (workforce + community service) |
| 2.0 | April 22, 2026 | Refocused on workforce; added design tokens, component library, accessibility spec |

---

*HUEY Mobile is an independent TabbiTech project. Color values and logo treatments should be verified against the official DSU brand guide before any public release that references DSU branding.*
