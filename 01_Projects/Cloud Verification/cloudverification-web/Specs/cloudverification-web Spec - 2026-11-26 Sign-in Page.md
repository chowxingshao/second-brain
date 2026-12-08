---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/257bdeb2937d64fa874b15eb55a750818cc53983/docs/superpowers/specs/2026-11-26-sign-in-page-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-26-sign-in-page-design.md](https://github.com/greenstem-web/cloudverification-web/blob/257bdeb2937d64fa874b15eb55a750818cc53983/docs/superpowers/specs/2026-11-26-sign-in-page-design.md) at `257bdeb`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Sign-in page: split layout, brand panel, password toggle: design

Sub-project E of the November 2026 polish round (`docs/superpowers/polish-roadmap.md`). A to D are
done; H, I, J, F and G get their own specs. E reshapes the guest pages (sign-in and forgot
password), which share `AuthLayout`.

## Goal

The user asked (reference: a "Lawyered Up" split sign-in page, form on the left, brand panel with
a headline and a product screenshot on the right):

1. Change the logo beside "Cloud Verification".
2. Put "Forgot password" on the same row as "Remember me", and shorten the checkbox label to
   "Remember me".
3. Move the privacy link and the theme toggle elsewhere; the page has room.
4. Follow the reference's split layout, but with the form on the **right**.

## Decisions

- **Build refinements (2026-11-26, plan `plans/2026-11-26-sign-in-page.md`).** The password toggle
  keeps one name, "Show password", and only `aria-pressed` changes (one key,
  `passwordInput.show`). Only the preview is `aria-hidden`; the headline stays readable, and the
  whole panel is `display: none` below `lg`. The privacy page also takes the GS logo. Playwright
  locators for the "Password" field use `{ exact: true }`, since `getByLabel` would also match the
  toggle. The privacy line's `<Trans>` tag is `<policy>`, not `<link>`: `link` is a void HTML
  element, so i18next closed it before its text.
- **Logo: the Greenstem "GS" globe** (`public/brand/greenstem-logo.png`), the one the sidebar and
  the favicon already use. It replaces the generic `Logo` icon on the guest pages.
- **Approach: rebuild `AuthLayout` as the split shell.** Sign-in and forgot password both get it,
  since they already share the layout. Rejected: the split on sign-in only (two layouts, two
  looks); the real shell components inside the preview (ties sign-in to the shell's data,
  permissions and providers, and anything focusable would need hiding).
- **Brand panel: a headline and a drawn app preview**, not a screenshot image. The preview is
  markup and tokens, so it follows the theme and the language and never goes stale.
- **Placement: logo row and a bottom line.** The form column's top row holds the logo and the app
  name (left) and the theme toggle (right); the privacy link becomes a small line at the bottom.
- **Password show/hide everywhere.** One `PasswordInput` primitive, used in all eight password
  fields across five forms.
- **The panel shows from `lg`** (1024px, `WIDE_QUERY`, the same fold point as D). Below it, the
  form column takes the whole screen.

## Layout (`src/components/layout/auth-layout.tsx`)

- The page fills the viewport (`min-h-svh`). From `lg`, a two-column grid (`lg:grid-cols-2`):
  - **Left: the brand panel** (`hidden lg:flex`), inset from the page edge with padding and
    rounded corners, `overflow-hidden`.
  - **Right: the form column**, a full-height flex column:
    1. **Top row:** the GS logo (`<img src="/brand/greenstem-logo.png" alt="">`) and
       `env.VITE_APP_NAME` on the left, `ThemeToggle` on the right.
    2. **Middle:** `<main id="main-content" tabIndex={-1}>`, vertically centred, `w-full max-w-sm`,
       holding the route's content.
    3. **Bottom line:** small muted text, "By signing in, you agree to our <policy>Privacy
       policy</policy>." (`<Trans>`, the link to `paths.privacy()`).
- **No card.** The form sits flat on the page, as in the reference. The login and forgot-password
  pages drop `CardHeader` / `CardContent` for `AuthHeading` and a plain `grid gap-4`.
- `AuthLayout` keeps its name, its export from `@/components/layout` and its `children` prop, so
  `src/app/routes/guest-layout.tsx` does not change.

### Panel colour tokens (`src/styles/tokens.css`)

`--primary` turns light emerald in dark mode, which would glare as a large surface. Three new
tokens, each with light and dark values, keep the panel a deep emerald in both themes:

| Token                       | Use                                       |
| --------------------------- | ----------------------------------------- |
| `--auth-panel`              | the panel's background                    |
| `--auth-panel-foreground`   | the headline and the sub-line             |
| `--auth-panel-accent`       | the highlighted phrase in the headline    |

They are exposed as Tailwind colour utilities (`bg-auth-panel`, `text-auth-panel-foreground`,
`text-auth-panel-accent`) the same way as the existing tokens, and listed in `customization.md`.
The accent must pass WCAG AA contrast (4.5:1 at the headline's size, or 3:1 if it is large text)
against `--auth-panel` in both themes; so must the foreground.

## Brand panel

`src/components/layout/auth-brand-panel.tsx` (the headline and the preview) and
`auth-preview.tsx`, both used only by `AuthLayout` and not exported from the barrel.

- **Headline**, large, in `text-auth-panel-foreground`, one phrase in `text-auth-panel-accent`.
  One key rendered with `<Trans>`:
  `"Secure <accent>device verification</accent> and subscription management for every company."`
  Under it, one muted line: "Staff and company accounts sign in here."
  The headline is a `<p>`, not a heading: the page's only `h1` is the form's title.
- **`AuthPreview`:** a mock app window in the lower part of the panel, anchored to the bottom right
  and bleeding off both edges (like the reference). Drawn with `bg-card`, `border-border` and the
  text tokens, so it follows light and dark. It contains:
  - a top bar: the GS logo, the app name, a fake search pill;
  - a narrow sidebar of six rows (icon and label), reusing the real `nav.*` strings: Applications,
    Companies, Users, Devices, Subscriptions, Staff;
  - a main area: a greeting ("Good morning") and four stat cards with fixed demo numbers: Active
    devices 128, Pending approvals 6, Subscriptions 42, Expiring soon 3. The labels are translated;
    the numbers are literals in the component.
- **Inert.** The preview's root is `aria-hidden="true"` and `inert`; nothing in it is a link or a
  button. It fetches nothing. No motion (that is sub-project H).

## Form

### `AuthHeading` (`src/components/layout/auth-heading.tsx`)

`<AuthHeading title description />`: an `h1` (`text-2xl`, semibold; `text-3xl` from `md`) and a
muted description. Used by sign-in and forgot password in place of `CardHeader` / `CardTitle`.
Exported from `@/components/layout`.

### Sign-in (`src/app/routes/login.tsx`)

- Copy (`common.json`, `auth.*`):
  - `title`: "Welcome back" (the `h1`; the tab title `pages.login` stays "Sign in").
  - `description`: "Sign in with your email and password."
  - `rememberMe`: "Remember me".
- Order: Email, Password, the **remember row**, a full-width Sign in button, then the mock-only
  demo hint (unchanged).
- **Remember row:** `flex items-center justify-between gap-2`; the checkbox and its "Remember me"
  label on the left, the "Forgot password?" link (`paths.forgotPassword()`) on the right. The
  Password label row keeps only the label.
- The privacy link leaves `login.tsx` (the layout has it). `auth.privacy` is replaced by the
  layout's `auth.privacyNotice` sentence.
- The company-picker and set-new-password steps are unchanged; they sit flat instead of in a card.
- Unchanged: the sign-in logic, `RequireGuest` and its redirects, validation, the API calls.

### Forgot password (`src/features/account/components/forgot-password-page.tsx`)

`AuthHeading` replaces the card header; its steps are unchanged.

### `PasswordInput` (`src/components/ui/password-input.tsx`)

- Wraps `Input` in a `relative` container and adds a ghost icon `Button` (`type="button"`) inside
  the right edge; the input gets right padding so text never runs under it.
- The button swaps the input's `type` between `password` and `text`. Its `aria-label` is "Show
  password" or "Hide password" (`common.password.show` / `.hide`) and it sets `aria-pressed`.
- `Eye` and `EyeOff` are added to the icon barrel (`src/components/ui/icons.ts`).
- It passes `ref` and every other prop to the `<input>`, so React Hook Form's `{...field}` and
  `FormControl`'s `id` / `aria-*` land on the input (its label still targets the input, not the
  button). `disabled` also disables the toggle.
- Used in all eight password fields:
  - `src/app/routes/login.tsx` (1)
  - `src/features/account/components/forgot-password-page.tsx` (2)
  - `src/features/account/components/change-password-form.tsx` (3)
  - `src/features/companies/components/company-create-form.tsx` (1)
  - `src/features/companies/components/company-fields.tsx` (1)

## Testing

- **Unit**
  - `password-input.test.tsx` (new): starts masked; the toggle reveals and masks again, and its
    label and `aria-pressed` follow; `ref` and `disabled` pass through.
  - `auth-layout.test.tsx` (new): the logo row (the name and the theme toggle) and the privacy line
    render; the brand panel is `aria-hidden` and holds nothing focusable; one `h1`, the page's.
  - `login.test.tsx`, `App.test.tsx`, `router.test.tsx` (updated): the heading "Welcome back", the
    "Remember me" label, "Forgot password?" on the remember row, the privacy link from the layout.
  - Forms switched to `PasswordInput` keep their tests: the labels are unchanged, so
    `getByLabelText('Password')` still finds the input.
- **Storybook:** `auth-layout.stories.tsx` shows the split layout; `password-input.stories.tsx`
  is new.
- **E2E:** `e2e/auth.spec.ts` and `e2e/fixtures.ts` take the new heading and label. A new check:
  at 1280px the brand panel shows; at 375px it is hidden and the logo row shows; the password
  toggle reveals the text. `e2e/a11y.spec.ts` keeps running axe on sign-in and forgot password.
- **Manual:** the `web-mocks` preview at 375, 768, 1024 and 1280px, light and dark.
- **Gates:** `pnpm lint && pnpm typecheck && pnpm test`, then `pnpm test:e2e`.

## Docs

- `docs/auth.md`: a "Sign-in page" note (the layout, the panel, what the preview is).
- `docs/design-system.md` (or `docs/forms.md`): `PasswordInput`, and the `--auth-panel*` tokens.
- `docs/customization.md`: the panel tokens and the headline key, to change when rebranding.
- `docs/superpowers/polish-roadmap.md`: E ticked off.

## Out of scope

- Motion on the panel or the preview (H).
- Sign-in features the reference shows but this app does not have: "Continue with Google", "Create
  an account", Terms of use.
- Placeholders in the email and password fields.
