# AI and agent patterns

For any feature where a model writes, suggests, decides or acts. Trust is the design problem: NN/g's State of UX 2026 names trust (transparency, control, consistency, support when it fails) as the core of AI experiences, and describes widespread AI fatigue with features that add steps instead of removing them.

## Contents
1. Decide whether it should be AI at all
2. Entry points
3. Input: helping people ask
4. Output: generation, streaming and editing
5. Sources, confidence and limits
6. Agents that take actions
7. Generative UI
8. Errors and failure
9. Privacy and data
10. Copy and naming

---

## 1. Decide whether it should be AI at all

Use AI where the user has a fuzzy goal and a lot of material (summarise, draft, find, classify, explain). Use normal controls where the task is precise and quick (set a date, pick a plan, toggle a setting). A dropdown is better than a chat box for choosing from five options.

## 2. Entry points

- Put the AI action where the work happens, named by its outcome: "Buat draf pengingat" next to an overdue invoice, not a generic sparkle button in the corner.
- A sparkle icon alone says "AI" but not what it does. Label it.
- A side panel assistant suits tools with many objects; inline suggestions suit writing; a command palette entry suits power users. Avoid putting a chat bubble on every page by default.

## 3. Input: helping people ask

- Offer 3-4 concrete starting suggestions based on the current context, not generic ones.
- Let people attach or point at the thing they mean (select rows, @mention a file) instead of describing it.
- Show what context the AI will use ("Menggunakan: 12 invoice bulan ini").
- Keep the input usable on phones: it grows with content, and send is reachable by thumb.

## 4. Output: generation, streaming and editing

- Stream the text, and show a clear **Stop** button while it generates.
- The result is a draft the user owns: editable in place, with "Coba lagi" (regenerate), "Lebih singkat / Lebih formal" style adjustments, and "Pakai" (insert/apply) as separate actions.
- Keep previous versions reachable when regenerating.
- Long-running work (over ~10 seconds): show steps or progress, let people leave and come back, notify when done.

## 5. Sources, confidence and limits

- Link claims to their sources (documents, rows, web pages), close to the claim.
- When the AI is unsure or missing data, say so in the answer instead of guessing; design a visual style for "not sure" and "could not find".
- Do not show fake precision (a "92% confidence" number users cannot interpret); plain language works better ("Berdasarkan 3 dokumen", "Tidak menemukan data Oktober").
- Label AI-generated content where people could mistake it for human-written or verified content.

## 6. Agents that take actions

Patterns that practitioners converge on in 2025-2026 (names vary between sources):

- **Intent preview / plan first**: before acting, show the plan in plain steps ("Saya akan: 1. mencari 4 invoice telat, 2. menyiapkan pesan WhatsApp, 3. menunggu persetujuanmu"). The user can edit or remove steps.
- **Autonomy levels**: let the user choose how much the agent does alone (suggest only / act with approval / act and report) per type of action, visible near the agent, not buried in settings.
- **Approval gates**: anything that spends money, sends messages to other people, deletes, or is hard to undo needs explicit approval, showing exactly what will happen (the message text, the amount, the recipients).
- **Activity log**: a readable list of what the agent did, when, and with what result, with undo where possible.
- **Interrupt and take over**: pause, stop, and edit at any step; the agent picks up from the user's changes.
- **Escalation**: when stuck, the agent says what it needs and hands back control instead of looping.
- Tool use disclosure: show which tools or data the agent touched ("Membaca: kalender, invoice").

## 7. Generative UI

Interfaces assembled by the model at run time (cards, forms, charts generated for the request) are in production in some products. Constrain them:

- Generate from your own component library and tokens, not free-form HTML, so the result is consistent and accessible.
- Keep navigation and the core layout stable; generate content areas, not the frame. Layouts that change every time hurt learnability.
- Validate generated UI (labels, contrast, states) the same way as hand-built UI.

## 8. Errors and failure

- Expect wrong answers. Make correcting the AI easy (edit, "Itu salah" feedback with a reason, retry with a hint).
- Fail visibly and specifically: "Tidak bisa membaca PDF ini (terkunci kata sandi)", not "Something went wrong".
- Provide the non-AI path for the same task.

## 9. Privacy and data

- Say what data is sent and whether it is used for training, at the point of use, in one sentence with a link to details.
- Let people remove or exclude items from context; respect workspace and permission boundaries in what the AI can see.

## 10. Copy and naming

- Name features by what they do ("Ringkas rapat"), not with brand-y AI names.
- No anthropomorphic filler ("Tentu! Saya senang membantu!"). Answers start with the answer.
- Disclaimers short and specific to the risk ("Periksa angka sebelum mengirim"), not a generic "AI can make mistakes" everywhere.

Sources: NN/g State of UX 2026 (summaries; report at nngroup.com/reports/state-ux); setproduct.com "AI agent UI design patterns"; fuselabcreative.com "UI design for AI agents"; uxmag "Agentic UX". Pattern names differ across sources; the behaviours above are what they agree on.
