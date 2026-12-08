---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-26-motion-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-26-motion-design.md](https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-26-motion-design.md) at `aeeeece`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Motion: screen enter and skeleton-to-content: design

Sub-project H of the November 2026 polish round (`docs/superpowers/polish-roadmap.md`). A-D are
done; E (sign-in page) is being built in parallel on `rebuild`, so H is built on its own branch,
`polish-h-motion`, and merges into `rebuild` only on the user's word.

## Goal

The user asked for more animation and transitions:

1. When a screen opens.
2. When a skeleton changes into the real UI.

The motion tokens (`--duration-*`, `--ease-*`, `--move-*`) and utilities (`enter`, `exit`,
`stagger`, `shimmer`, `interactive`, `press`, `hover-lift` in `src/styles/globals.css`) already
exist and are mostly unused.

## Decisions

- **Build refinements (2026-11-26).**
  - `stagger` now holds every child past the eighth to the eighth step. Before, a ninth card had
    no delay and came in with the first, ahead of the rows above it.
  - The unit tests get a minimal `AnimationEvent` (`src/test/animation-event.ts`, loaded first in
    `setup.ts`). jsdom has none, so React listened for `webkitAnimationEnd` and
    `fireEvent.animationEnd` never reached `onAnimationEnd`. Browsers are unaffected.
- **Plan refinements (2026-11-26, plan `plans/2026-11-26-motion.md`).**
  - `usePlayOnce` takes no ref. It returns `{ played, onAnimationEnd }`, and the caller puts the
    handler on its element. It listens to `animationend` only: React has no `onAnimationCancel`.
    A hidden `<Activity>` disconnects effects, so a ref listener would miss the cancel too. A tab
    hidden within the 200 ms of its entrance replays the entrance once when shown again; that is
    accepted. Only the entrance keyframes count (`enter-rise`, `fade-soft`), so an infinite
    shimmer or a hover transition inside never holds it open.
  - `ScreenEnter` takes no key. A tab's pathname never changes (tab keys are pathname-based), and a
    different route remounts the route element anyway.
  - `AsyncBoundary` doesn't change. Its fallback never shows in this app: each route's own
    `Suspense` in `TabPanel` catches a page's lazy chunk and its suspense queries first, and
    `ScreenEnter` sits inside that `Suspense`, so such a page rises in when it is ready.
    `PageBoundary` wraps the whole shell, where a wrapper `div` would only add risk.
  - The audit of the 25 `QueryState` call sites found none that changes under the wrapper `div`.
    Every page's real parent is the tab panel (a block). The two fragments of `TabsContent` show
    one panel at a time, and their `flex-1` has no effect today. No page puts a `position: fixed`
    element inside the panel.
- **Only new screens enter.** The entrance plays when a tab opens or its page changes, never when
  you switch back to a tab that is already open. Replaying on every switch tires quickly in an app
  people jump around all day. Keyed on the **pathname**: filters, search, paging and record
  sections (`?section=…`) live in the query string, so they never replay it.
- **The screen rises; a swap fades.** A screen enters with `enter` (fade and a `--move-sm` rise).
  Content replacing a skeleton fades in place (`enter-fade`, opacity only), so a slow screen does
  not move twice.
- **Skeleton-to-content fades only when a skeleton was shown.** When data arrives before
  `SKELETON_DELAY_MS`, the screen enter already covers it and nothing more plays. The fade covers
  whatever replaces the skeleton: the content, the empty view or the error view.
- **Card views stagger; tables come in as one block.** The first 8 cards in a card grid enter 50 ms
  apart (the existing `stagger`); later cards land with the eighth. Rows trickling in would make a
  table feel slow. The stagger plays when the grid first appears (screen open, skeleton to
  content, switching from table to card view), not on filter, sort or page changes.
- **Skeletons shimmer.** `Skeleton` swaps `animate-pulse` for the existing `shimmer` sweep. Under
  reduced motion it rests as a plain `--muted` block.
- **CSS utilities with a play-once guard** (approach 1). A hidden workspace tab is `display: none`,
  and showing it again restarts every CSS animation inside it; a hook drops the animation class
  once it has played. Rejected: GSAP through `useGsap` (moves motion out of the tokens, needs its
  own reduced-motion path, and ships JavaScript for what CSS does), and the View Transitions API
  (focusing a tab is also a navigation, so a new screen is hard to tell from a revealed tab, and
  React's `<ViewTransition>` is not stable).
- **No new tokens.** Everything uses the existing motion tokens. (E is adding colour tokens in
  `tokens.css` at the same time; staying out of that file also avoids a merge conflict.)

## Design

### 1. Building blocks

**`enter-fade` utility** (`src/styles/globals.css`, in the motion layer, beside `enter`):

```css
@keyframes fade-soft {
  from {
    opacity: 0;
  }
}

@utility enter-fade {
  animation: fade-soft var(--duration-normal) var(--ease-entrance) both;
}
```

The keyframes are named `fade-soft` because `tw-animate-css` already defines a global `fade-in`.

**`shimmer` at rest under reduced motion.** The global reduced-motion block runs every animation
once for 0.01 ms, which would leave the sweep frozen as a half gradient. The utility gains:

```css
@media (prefers-reduced-motion: reduce) {
  background-image: none;
}
```

so the element shows its own background colour (`bg-muted` on `Skeleton`).

**`usePlayOnce(ref)`** (`src/hooks/use-play-once.ts`) returns `played: boolean`, false until the
element's entrance has finished:

- It returns `{ played, onAnimationEnd }`; the caller puts `onAnimationEnd` on its element.
  `animationend` bubbles, so the element hears its children's too.
- On each event it asks `element.getAnimations({ subtree: true })` whether an entrance
  (`enter-rise` or `fade-soft`) is still running; when none is, it sets `played`. That covers a
  stagger (eight children ending at different times).
- A tab hidden within its entrance's 200 ms replays the entrance once when shown again (see
  Decisions).
- Under reduced motion the animation lasts 0.01 ms and still fires `animationend`, so `played`
  flips at once.
- Where `getAnimations` doesn't exist (jsdom), the first event sets `played`.
- Once `played` is true it stays true for the life of the component.

Callers put their animation class on while `!played` and drop it after, so nothing is left to
restart when a hidden tab shows again.

### 2. Screen enter

**`ScreenEnter`** (`src/components/workspace/screen-enter.tsx`, internal to the workspace): a `div`
with `enter` until `usePlayOnce` reports played, then no class.

In `TabPanel` (`src/components/workspace/workspace.tsx`) it wraps the page **inside** each route's
`<Suspense>`:

```tsx
<Suspense fallback={<PageLoader />}>
  <ScreenEnter>{/* RequirePermission + Component, as today */}</ScreenEnter>
</Suspense>
```

Inside the `Suspense`, it mounts only once the page's lazy chunk has loaded. Outside, a slow chunk
would spend the entrance on an empty panel and the page would then pop in.

What you see:

- **Opening a tab:** the page header and body fade and rise together.
- **A page that loads data:** the screen enters, the skeleton shows after its delay, then the
  content fades in (section 4).
- **Switching back to an open tab:** nothing plays; the class is already gone.

The wrapper has a `transform` while it animates. The sticky page header is unaffected, but a
`position: fixed` element inside a page would be positioned against the wrapper for those 200 ms.
Dialogs, sheets and menus portal out of the page, and no page puts another `fixed` element inside
the panel (checked for the plan).

### 3. Card stagger

**`CardGrid`** (`src/components/ui/card-grid.tsx`) renders the list markup all ten card views
repeat today:

```tsx
<CardGrid aria-label={t('list.title')}>
  {companies.map((company) => <li key={company.companyCode}>…</li>)}
</CardGrid>
```

- It renders `<ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">`, merging `className`, and
  passes every other `ul` prop through.
- Until `usePlayOnce` reports played, the `ul` has `stagger` and its direct children have `enter`
  (`*:enter`). Then both drop.
- Cards that mount later (a filter, sort or page change: the list queries use `keepPreviousData`,
  so the grid stays mounted) get no class and simply appear.
- The animation is on the `<li>`, not the `Card`. I (hover states) will put `hover-lift` on cards;
  both use `transform`, so they stay on different elements.
- When a filter empties the list and is then cleared, the grid comes back as a fresh appearance and
  staggers again. That is intended.

The ten card views swap their `<ul>` for `CardGrid`: `application-cards`, `audit-log-cards`,
`company-cards`, `device-cards`, `mobile-sessions-cards`, `deliveries-cards`,
`notifications-cards`, `staff-cards`, `subscription-cards`, `user-cards`.

On a cached screen open, the screen rises `--move-sm` and the cards rise another `--move-sm` inside
it: half a rem in all, read as one cascade.

### 4. Skeleton to content

**`Delayed`** gains an optional `onShow` callback, called once when it starts rendering its
children.

**`FadeIn`** (`src/components/feedback/fade-in.tsx`, internal to `feedback`): a `div` that has
`enter-fade` while `active` is true and `usePlayOnce` hasn't reported played.

**`QueryState`** remembers whether its loading view was shown (through `Delayed`'s `onShow`) and
always wraps the view it returns for data, empty or error in `FadeIn`, with `active` set to that
flag. Always wrapping keeps the layout the same whether or not a skeleton showed. None of the 25
`QueryState` call sites changes under the wrapper (see Decisions).

**`AsyncBoundary`** doesn't change (see Decisions).

**`Skeleton`** (`src/components/ui/skeleton.tsx`) changes `animate-pulse rounded-md bg-accent` to
`rounded-md bg-muted shimmer`; the skeleton presets follow. `PageLoader` is a spinner and doesn't
change. The sweep from `--muted` to `--accent` is checked in the browser, light and dark, now that
A has tinted `--accent`.

### 5. Docs and stories

- `docs/design-system.md`, "Motion": `enter-fade`, `usePlayOnce`, `CardGrid`, and which motion goes
  where (a screen rises, a swap fades, a card grid staggers, a skeleton shimmers), each played once.
- `docs/workspace.md`: the screen enter and the "only new screens" rule.
- `src/styles/motion.stories.tsx`: `enter-fade`. A `CardGrid` story.
- `docs/superpowers/polish-roadmap.md`: the H row.

## Testing

Unit tests sit next to the code and render through `@/test/render`.

- **`usePlayOnce`:** false at first; true after `animationend` when `getAnimations` is missing;
  stays false while a stubbed `getAnimations` still reports a running entrance; ignores other
  running animations (a shimmer).
- **`ScreenEnter`:** `enter` on mount, gone after `animationend`; hiding and showing the tab
  doesn't bring it back; a newly opened tab plays.
- **`CardGrid`:** a list with its label; children have `enter` until played; a child added after
  that has none.
- **`Delayed`:** calls `onShow` once, after the delay.
- **`QueryState`** (fake timers): data before the delay renders no `enter-fade`; after the skeleton
  showed, the content, the empty view and the error view each render with `enter-fade`.
- **`Skeleton`:** has `shimmer`, not `animate-pulse`.
- The design-token guard and the existing suites keep passing, including the card views' tests
  after the `CardGrid` swap.

**E2E** (`e2e/motion.spec.ts`):

- Open a list tab: its screen wrapper ends with no `enter` class.
- Open another tab and switch back: the class doesn't return.
- Under `reducedMotion: 'reduce'`, a skeleton has no background image.

Playwright waits for elements to be stable before acting, so the rest of the suite should not get
flakier. `pnpm test:e2e` runs only when E's session isn't using port 4173.

## Out of scope

- The sign-in and forgot-password pages were left out while E rebuilt them. They got their entrance
  after E landed: each page in `<main>` rises in, keyed on the path, and the brand panel staggers
  its headline, then its preview, one `--duration-fast` step apart (docs/auth.md).
- Hover lift (I) and clickable cards (J).
- Dialogs, sheets and menus: they already animate through `tw-animate-css`.
- Switching a record's section, and exit animations.
- New motion tokens.
