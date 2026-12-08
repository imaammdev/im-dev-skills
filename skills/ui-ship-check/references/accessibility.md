# Accessibility patterns

Use the native element first. Each pattern below lists what the browser gives you free, what you must add, and the common mistake.

## Contents
1. Buttons and links
2. Forms
3. Dialogs (modals)
4. Menus and disclosure
5. Tabs
6. Images and icons
7. Skip link and landmarks
8. Live updates (toasts, async results)
9. ARIA mistakes to avoid
10. Contrast quick reference

---

## 1. Buttons and links

- Goes somewhere: `<a href="/path">`. Does something on this page: `<button type="button">`. Submits a form: `<button type="submit">`.
- Icon-only buttons need a name: `<button aria-label="Close">` with the icon `aria-hidden="true"`.
- Mistake: `<div onClick>` or `<span class="btn">`. No focus, no Enter/Space, not announced. If you truly cannot use `<button>`, add `role="button" tabindex="0"` and handle Enter and Space, but use the button.
- Mistake: "Click here" / "Read more" repeated. Name the destination: "Read the pricing FAQ".
- Disabled: prefer `disabled` on a real button, and say why nearby if it is not obvious.

## 2. Forms

```html
<label for="email">Email</label>
<input id="email" name="email" type="email" autocomplete="email" required
       aria-describedby="email-hint email-error" aria-invalid="false">
<p id="email-hint">We send the receipt here.</p>
<p id="email-error" hidden>Enter an email like name@example.com.</p>
```

- Every field has a visible `<label>`. Placeholders disappear on typing and often fail contrast.
- Correct `type` and `autocomplete` give phones the right keyboard and enable autofill.
- On error: set `aria-invalid="true"`, show the message next to the field, link it with `aria-describedby`, and move focus to the first invalid field on submit.
- Group radios and checkboxes in `<fieldset>` with a `<legend>`.
- While submitting: disable the submit button or show progress, and prevent double submits.
- Success: say what happened ("Saved. We emailed a copy to you@example.com").

## 3. Dialogs (modals)

- Prefer `<dialog>` with `showModal()`: it handles focus trapping, Escape and the backdrop.
- Give it a name: `aria-labelledby` pointing to its heading.
- On open, focus the first useful control (or the dialog). On close, return focus to the element that opened it.
- The page behind must not scroll or be reachable by Tab while it is open (`showModal()` does this).
- Mistake: a `div` overlay with no focus handling; Tab walks into the page behind it.

## 4. Menus and disclosure

- A nav menu button: `<button aria-expanded="false" aria-controls="nav-menu">Menu</button>`; toggle `aria-expanded` and the menu's visibility. Escape closes it and returns focus to the button.
- FAQ / accordions: `<details><summary>Question</summary>Answer</details>` works with no JS.
- Do not use `role="menu"` for site navigation; it is for app-style menus with arrow-key handling. Plain links in a `<nav>` list are right for navigation.

## 5. Tabs

- `role="tablist"` containing `role="tab"` buttons with `aria-selected` and `aria-controls`; panels with `role="tabpanel"` and `aria-labelledby`.
- Arrow keys move between tabs; Tab moves into the panel. Only the selected tab has `tabindex="0"`, others `-1`.
- If this is too much, plain buttons that switch content with `aria-pressed` are acceptable for simple cases.

## 6. Images and icons

- Informative image: `alt` says what it shows that matters here ("Line chart: signups doubled in March").
- Decorative image: `alt=""` (present but empty), so screen readers skip it.
- Inline SVG icons next to text: `aria-hidden="true"`. Standalone icon with meaning: `role="img" aria-label="..."`.
- Text in images is not readable or translatable; use real text.

## 7. Skip link and landmarks

```html
<a class="skip-link" href="#main">Skip to content</a>
<header>...</header><nav aria-label="Main">...</nav>
<main id="main">...</main><footer>...</footer>
```

The skip link can be visually hidden until focused. One `<main>` per page; label multiple `<nav>`s.

## 8. Live updates

- Toasts and async results that appear without a page change: put them in a container with `role="status"` (polite) or `role="alert"` (urgent errors only).
- Do not auto-dismiss errors. Messages with an action ("Undo") should stay at least 5 seconds and pause on hover/focus.

## 9. ARIA mistakes to avoid

- ARIA that repeats the native role (`<button role="button">`) or contradicts it (`<a role="button" href>` that navigates).
- `aria-label` on a `div` or `span` with no role (it is ignored).
- `aria-hidden="true"` on something focusable: it can be tabbed to but is announced as nothing.
- `tabindex` above 0: breaks reading order.
- Hiding the focus outline (`outline: none`) with no `:focus-visible` replacement.

## 10. Contrast quick reference (WCAG 2.x AA)

| What | Minimum |
|---|---|
| Body text (under 24px, or under 18.66px bold) | 4.5:1 |
| Large text (24px+, or 18.66px+ bold) | 3:1 |
| Icons, input borders, focus rings, chart lines that carry meaning | 3:1 against what is next to them |
| Disabled controls, pure decoration, logos | no requirement |

Text on images or gradients: measure against the lightest/darkest part under the text, or add a solid or scrim background. `scripts/contrast.py` computes ratios; `scripts/check_page.py` measures rendered text but skips text over background images, so check those by eye.
