# UX patterns by task

Each entry: when to use it, how, and the common mistake. Choose by the job the screen does.

## Contents
1. Navigation
2. Onboarding and first use
3. Sign-in and accounts (passkeys, OTP)
4. Forms
5. Search, filters and sorting
6. Lists, tables and cards
7. Dashboards
8. Checkout and payment (with Indonesian methods)
9. Notifications and feedback
10. Settings and preferences
11. Empty, loading, error and offline states
12. Destructive and irreversible actions
13. Indonesia: local conventions
14. Counting a flow's cost (the happy path)

---

## 1. Navigation

- **Phone app with 3-5 main areas**: a bottom tab bar (labels plus icons, never icons alone). Keep the thumb zone for the most used actions.
- **More than 5 areas, or a content site**: a top bar with a menu button that opens a full-height panel; put search at the top of it.
- **Desktop web app**: a left sidebar (collapsible) for areas, a top bar for global actions (search, account, notifications).
- **Marketing site**: 4-6 top links, one primary CTA on the right; the same CTA repeated at the end of the page.
- **Command palette** (Ctrl/Cmd+K) for power users in tools with many actions; it complements navigation, never replaces it.
- Show where the user is: the active tab or link is styled clearly and has `aria-current="page"`.
- **Mistake**: hiding the main areas of a phone app behind a hamburger menu; it cuts their use sharply. Another: navigation that changes per page.

## 2. Onboarding and first use

- Let people do the main job before asking for anything that is not needed for it. Ask for an account at the moment it is needed (to save, to pay, to share).
- Replace tours with **useful empty states**: the first screen explains what goes here and offers the first action ("Buat invoice pertama").
- Offer sample data or a template when a blank start is hard ("Coba dengan contoh").
- A checklist of 3-5 setup steps works for tools that need configuration; let people dismiss it.
- **Mistake**: a 5-screen carousel before the app, or asking for notification permission on first launch with no context.

## 3. Sign-in and accounts

- **Passkeys** are the current default for new consumer products: offer "Masuk dengan passkey" and use conditional UI so the browser suggests a passkey in the username field (`autocomplete="username webauthn"`). Offer to create a passkey right after a successful sign-in, not as a separate setup. Keep a fallback (email link or OTP) for devices without one.
- **OTP**: one input field (or segmented boxes that act as one field), `autocomplete="one-time-code"`, `inputmode="numeric"`, paste supported, a visible resend timer, and the channel named ("Kode dikirim lewat WhatsApp ke 0812-xxxx-5678"). In Indonesia, WhatsApp OTP is common and often preferred over SMS.
- Social sign-in: only providers your users have; Google is the most common for Indonesian consumers.
- Never require a password confirmation field; offer a show/hide toggle instead.
- **Mistake**: forcing account creation before showing value; password rules shown only after an error.

## 4. Forms

- One column. Labels above fields. Group related fields with a heading.
- Ask only what you need now; mark the few optional fields "(opsional)" rather than every required one with an asterisk.
- Right input types and `autocomplete` values (name, email, tel, street-address, postal-code, cc-number); `inputmode` for numbers.
- Validate when the user leaves a field, and again on submit; put the message under the field in plain words, and move focus to the first error.
- Long forms: split into steps with a visible progress indicator and the ability to go back without losing input. Save drafts.
- Primary button at the end, labelled with the outcome ("Kirim invoice", not "Submit").
- **Mistake**: placeholder-only labels; clearing the form on an error; disabling the submit button without saying why.

## 5. Search, filters and sorting

- Search box visible where search is a main job (not behind an icon on desktop). Show recent and suggested searches when it is focused.
- Results update as filters change; show the result count; show active filters as removable chips with "Hapus semua".
- On phones, filters open in a bottom sheet with an "Apply (N hasil)" button.
- No results: say so, show what was searched, and offer to loosen filters or fix spelling.
- **Mistake**: filters that reset when you go back from a result; sort and filter mixed in one control.

## 6. Lists, tables and cards

- **Table** when people compare rows by the same attributes (invoices, orders). Sticky header, right-aligned numbers, sortable columns, row actions at the end. On phones, turn rows into stacked cards with label/value pairs, or keep a horizontally scrolling table inside its own container.
- **Cards** when items are visual or heterogeneous (products, articles). Whole card clickable through one link, with other actions as separate buttons.
- **List** for quick scanning and actions (messages, notifications).
- Pagination or "Muat lebih banyak" for anything people return to or share; infinite scroll only for feeds.
- Bulk actions: a checkbox per row, an action bar that appears when something is selected.

## 7. Dashboards

- Start from the decisions the user makes, not from the data you have. Each widget answers one question.
- Top row: 3-5 key numbers, each with its comparison (vs last period) and a link to the detail.
- Then the one chart that matters most, then lists of things needing action ("3 invoice telat bayar").
- Pick chart types by the question: trend over time (line), comparison (bar), part of whole (stacked bar; avoid pie for more than 3 parts), distribution (histogram).
- **Mistake**: a wall of equal-weight charts; numbers without context; decorative gauges.

## 8. Checkout and payment

General:
- Guest checkout allowed; account creation offered after payment.
- Show the total including all fees and shipping before the final step; no surprises on the last screen.
- Order summary always reachable (collapsible on phones).
- One clear primary button with the amount: "Bayar Rp149.000".
- After payment: a confirmation screen with what happens next, an order number, and a way to get a receipt.

Indonesian payment methods (order the list by what your users use; show logos plus names):
- **QRIS**: one code that works with any bank or e-wallet app. Show the QR large with the amount and merchant name, a countdown to expiry, and a "Simpan QR" / download button, because many people pay on the same phone they are looking at. Poll for the payment and move on automatically when it arrives.
- **Virtual Account (VA)**: show the VA number in large digits with a copy button, the bank name, the amount (with a copy button too), the deadline, and collapsible step-by-step instructions per channel (m-banking, ATM, internet banking).
- **E-wallets** (GoPay, OVO, DANA, ShopeePay): deep link into the app on mobile; QR on desktop.
- **Bank transfer, COD, pay later, minimarket (Alfamart/Indomaret)**: show the expected confirmation time for each.
- Pending state: a page the user can come back to ("Menunggu pembayaran") with the instructions and the timer; send the same link by email or WhatsApp.
- **Mistake**: a QR too small to scan from another device; no copy button on VA numbers; the instructions for all banks shown at once.

## 9. Notifications and feedback

- Inline feedback next to the thing that changed is better than a toast; use toasts for background results ("Invoice terkirim") with an undo when possible.
- Errors that need action stay until handled; do not auto-dismiss them.
- Push notifications: ask for permission after the user does something that benefits from them ("Kabari saya saat dibayar?"), and offer per-type controls.
- Badges count things that need action, not everything new.

## 10. Settings and preferences

- Group by what people look for (Akun, Notifikasi, Pembayaran, Privasi), with search when there are many.
- Toggles take effect immediately; forms with several fields use an explicit save.
- Put the dangerous settings (delete account) at the end, separated, with confirmation.
- Theme: Light / Dark / Follow system, defaulting to system.

## 11. Empty, loading, error and offline states

- **Empty**: what goes here, why it is empty, and the first action. Distinguish "nothing yet" from "nothing matches your filter".
- **Loading**: skeletons shaped like the content for page loads; a spinner or progress text for actions; keep layout stable. For anything over ~3 seconds, say what is happening.
- **Error**: what happened in plain words, whether the user's data is safe, and what to do (retry, contact). Never show raw error codes alone.
- **Offline / slow**: keep what is already loaded visible, queue actions where safe, and show a quiet banner. Important on Indonesian mobile data.

## 12. Destructive and irreversible actions

- Prefer undo over confirmation: do it, then offer "Batalkan" for several seconds.
- When undo is impossible (deleting an account, sending money), confirm in a dialog that names the thing and the consequence, with a specific button ("Hapus 3 invoice"), not "OK".
- For the most serious actions, ask the user to type the name or re-authenticate.
- **Mistake**: the destructive button styled as the primary action; confirmations for trivial actions, which teach people to click through.

## 13. Indonesia: local conventions

- **Money**: `Rp49.000` (dot for thousands, no decimals, no space); `Rp1,2 jt` for compact display. Use `Intl.NumberFormat('id-ID', {style: 'currency', currency: 'IDR', maximumFractionDigits: 0})`, which gives "Rp 49.000" with a no-break space; pick one style and keep it.
- **Dates and times**: `7 Des 2026`, `14.30` (24-hour with a dot) or `14:30`; WIB/WITA/WIT when time zones matter.
- **Phone numbers**: accept `08…`, `628…` and `+628…`; store as E.164 (`+62…`); display grouped (`0812-3456-7890`).
- **Addresses**: provinsi, kota/kabupaten, kecamatan, kelurahan, kode pos, plus a free-text detail field ("patokan": landmarks matter) and an optional map pin.
- **WhatsApp**: a "Hubungi lewat WhatsApp" link (`https://wa.me/62…?text=…`) is often expected for support and sales; sharing invoices, orders and receipts by WhatsApp link is a core flow, so make shared pages look good in link previews (Open Graph title, description, image).
- **Sending WhatsApp messages from the product** (reminders, receipts): through the WhatsApp Business Platform, messages a business starts outside the 24-hour customer-service window generally must use pre-approved templates. Design for it: free text from the user or an AI fills only the template's variables, or the default path is "Buka di WhatsApp", which opens the user's own WhatsApp with the text filled in. Confirm the current rules with the provider before promising automatic sending.
- **Language and register**: decide *kamu* or *Anda* and keep it across UI and messages; short, friendly microcopy; avoid literal translations of English UI idioms.
- **Devices and data**: test on a mid-range Android at 360-412px wide; keep pages light (compress images, few web fonts, lazy-load below the fold); avoid heavy blur and video backgrounds that drain battery.

## 14. Counting a flow's cost (the happy path)

Users do not experience the architecture; they experience the decisions, fields and waits between them and the result. Count them before and after a design change.

1. **Define the task**: start state ("logged-in owner on the dashboard, no invoices yet"), goal state ("invoice sent, confirmation visible"), persona (first-time or returning) and input (touch, mouse, keyboard).
2. **Walk the typical path** (through the running app, or through the code: route, component, handlers, requests, redirects) and record one row per action: screen, action, characters typed, wait, decision.
3. **Total**: clicks or taps (including opening dropdowns and closing dialogs), fields and characters typed (realistic: email ~20, name ~12, amount ~6), screens (routes and dialogs), decisions, blocking waits, context switches (leaving the app to find a code), scrolls to reach the next control. Mark each number as *measured* (ran it), *traced* (read the code) or *estimated* (say why).
4. **Optional time estimate** with the Keystroke-Level Model (Card, Moran and Newell): keystroke 0.28 s, point 1.1 s, click 0.2 s, hand move 0.4 s, think 1.35 s before each decision, each new screen and each field. It models an expert without errors: use it to compare versions, never to promise users a duration.
5. **Reduce**, roughly by impact:
   - remove the step (undo instead of a confirmation dialog);
   - default or infer (prefill from the profile, the last value, the object the user came from);
   - defer what is not needed for the first result;
   - merge screens, edit inline;
   - change the input (pick instead of type, search for long lists, `autocomplete="one-time-code"`);
   - shorten the route (a contextual entry point, deep links from WhatsApp or email to the exact step);
   - remove waits (prefetch, optimistic updates);
   - remove context switches (OTP autofill, "Buka di WhatsApp" with the text filled in).

Report it as a before/after table (clicks, fields, characters, screens, decisions, waits) with the main cut named.
