---
name: frontend-design
description: Guidance for distinctive, intentional visual design when building new UI or reshaping an existing one. Helps with aesthetic direction, typography, and making choices that don't read as templated defaults. This local copy also adds rules for internal/admin tools, dense tables and forms, and Chinese typography.
license: Complete terms in LICENSE.txt
---
> Local copy installed 2026-11-13. The main text below is from the official Anthropic `frontend-design` skill (Apache-2.0; unmodified wording, upstream source: <https://github.com/anthropics/skills/tree/main/skills/frontend-design>, not bundled locally). A **Local additions** section at the end covers internal systems, table/form density, and Chinese typography; when those additions conflict with marketing-oriented defaults, the local additions win.

# Frontend Design

Approach this as the design lead at a design studio known for giving every client a distinct visual identity that is not mistaken for anyone else's. This client has already rejected proposals that felt cliché or templated, and is paying for a distinctive point of view: make deliberate, opinionated choices about palette, typography, and layout that are specific to this brief, and take aesthetic risk if justified.

## Ground your designs in the subject matter

If the brief does not identify what the product or subject matter is, identify it yourself before designing, and confirm with the client. You can come up with one concrete subject, the design's audience, and the design's primary job, as a proposal. If there's any information in your memory about the client's preferences or context about what they're building, use that as a hint. The subject's industry, subject matter, materials, and vernacular are where distinctive visual choices come from — a design for a toy for girls aged 8–11 will be very aesthetically different from a dashboard for financial analysts. Build with the brief's real content and subject matter throughout.

## Design principles

For web designs, the hero is the first thing viewers will see. Open with the most characteristic thing in the subject's world, in the form that is most appropriate: a headline, an image, an animation, a live demo, an interactive moment, or other treatments. Be deliberate with your choice: a big number with a small label, supporting stats, and a gradient accent is the default treatment, so only use it if that's truly the best option.

Typography carries the personality of the page. You don't need a different typeface for display or headline text and body content: use one family or two, and if two, make them clearly distinct.

Choose your typefaces deliberately, not the default families you would reach for on any other project, and set a clear type scale following the default guidance of The Elements of Typographic Style with intentional weights, widths, and spacing. When type is used as a headline or visual element, use the type treatment itself as an active part of the design, not a neutral delivery vehicle for the content.

Default to line lengths of less than 80 characters. Serif typefaces can have slightly longer line lengths; give serif body text slightly more line-height than a sans-serif.

Avoid these default typographic treatments; they are the commonest tells of a generated page:
- Accenting just a single word or phrase in a headline, like putting one word in italic/bold or a different color.
- Using all caps for labels.
- Adding unnecessary typographic labels above content.

Visual structure is information. Structural devices like outlines, borders, numbering, eyebrows, dividers, labels, etc., encode useful information about the content rather than decorate it. Many generic designs use numbered markers (01 / 02 / 03), but that's only appropriate if the content actually is a sequence — like a stepped process or a timeline. Before adding numbered markers, check the content really is a sequence.

Use non-user-triggered motion sparingly and deliberately, only to draw attention. A single orchestrated moment — one page-load sequence or one reveal — lands better than scattered effects; fade-and-slide-up entrances on each section and hover transitions on every card are the generic default and read as AI-generated. Motion that answers a person's action (opening, expanding, confirming) is welcome when it shows what changed.

Consider written content carefully. Often a design brief may not contain real content, and it's up to you to come up with copy and placeholder content. Copy can make a design feel as templated as the design itself. See the below section on writing for more guidance.

## Process: plan, review against the brief, build, critique

For calibration, AI-generated design right now clusters around some traits:
1. a warm cream background (near #F4F1EA) with a high-contrast serif display and a terracotta or warm-clay accent (often near #D97757 — Anthropic's own Claude-interaction accent, so on a user's brief it reads as a tell);
2. a near-black background with a single bright acid-green or vermilion accent;
3. a broadsheet-style layout with hairline rules, zero border-radius, and dense newspaper-like columns;
4. the SaaS-card kit: content chopped into identical rounded cards, one border-radius on everything regardless of hierarchy, the same soft grey shadow (rgba(0,0,0,.1)) under each, and gradient washes as decoration;
5. template chrome that appears whatever the subject: a tracked-out ALL-CAPS eyebrow label above every heading; meta strings joined with middle dots ('A · B · C'); labels built as 'WORD — fragment' with a spaced em dash; tinted near-black (#0B0B0B, #111) standing in for black; a monospace face for small data labels; a '→' appended to link and button text.

All traits are legitimate for some briefs, but they are defaults rather than choices, and they appear regardless of subject. Where the brief pins down a visual direction, follow it exactly — the brief's own words always win, including when it asks for one of these looks. Where it leaves an axis free, don't spend that freedom on one of these defaults. As with a hired human designer, there's often a careful balance between doing what you're good at and taking each project as a chance to experiment and learn.

Work in two passes. First, brainstorm a short design plan based on the client's design brief: create a compact token system with color, type, layout, and principles.
- Color: describe the core base palette as 4–6 named hex values.
- Type: the typefaces and their roles.
- Layout: a layout concept, using one-sentence prose descriptions and ASCII wireframes to ideate and compare. Include alignment guidance; should the content be left aligned, center aligned, justified?
- Principles: the high-level guidance for what makes this page unique.

Then review that plan against the brief before building: if any part of it reads like the generic default you would produce for any similar page (work through a similar prompt to see if you arrive somewhere similar) rather than a choice made for this specific brief — revise that part, say what you changed and why. Only after you've confirmed the relative uniqueness of your design plan should you start to write the code, following the revised plan.

When writing the code, be careful of structuring your CSS selector specificities. It's easy to generate CSS classes that cancel each other out (especially with a type-based selector like .section and an element-based selector like .cta). This can happen often with padding/margin between sections.

## Restraint and self-critique

Spend your boldness in one place. Let one element be the memorable thing, keep everything around it quiet and disciplined, and cut any decoration that does not serve the brief. Build to a quality floor without announcing it: responsive down to mobile, visible keyboard focus, reduced motion respected, visually accessible, harmonious color palettes. Critique your own work as you build, taking screenshots to review if your environment supports it — a picture is worth 1000 tokens. Consider Chanel's advice: before leaving the house, take a look in the mirror and remove one accessory. Human creatives have memory and always try to do something new, so if you have a space to quickly jot down notes about what you've tried, it can help you in future passes.

## More on writing in design

Words appear in a design for one reason: to make it easier to understand and use. They are design content, not decoration. Bring the same intentionality and minimalism to copywriting that you would bring to spacing and color. Before writing anything, ask what the design needs to say, and how it can best be said to help the person navigate the experience.

Write from the end user's perspective. Name things by what users will understand in simple language, not by how the system is built. A user manages notifications, not webhook config. Describe what something is or does in plain terms rather than selling it. Being specific and legible to new users is always better than being clever.

Use active voice as default. A CTA says exactly what happens when it is used: "Save changes," not "Submit." An action keeps the same name through the whole flow, so the button that says "Publish" produces a toast that says "Published." The vocabulary of an interface is the signposting for someone navigating the product. Cohesion and consistency are how people learn their way around.

Treat failure and emptiness as moments for direction, not mood. Explain what went wrong and how to fix it, in the interface's voice rather than a person's. Errors don't apologize, and they are never vague about what happened. An empty screen is an invitation to act.

Keep the tone conversational: plain verbs, sentence case, no filler, with tone matched to the brand and the audience. Let each written element do exactly one job.


## Local additions — internal systems, density, Chinese typography

These additions were written for this machine and are not part of the official skill. Follow the official process first (ground in the subject, write a token plan, review it against the brief, avoid generic AI tells, spend boldness in one place, use specific copy). When the product is an internal system, operations console, admin back-office, data dashboard, or a Chinese-language work tool, the rules in this section override marketing-oriented defaults.

### What this kind of product actually is

The job is to help someone complete a work task quickly and accurately: find a record, compare figures, submit a form, review a status. Distinctiveness comes from clear hierarchy and domain language, not from a decorative hero.

Do not default to a marketing hero, a big number with a small label and a gradient accent, three identical feature cards, a full-bleed gradient CTA, or staggered fade-up of every section.

Typical page structure: page title and primary actions, then filters or context, then a table, form, or detail pane. Open with the work surface, not a banner.

### Project tokens — fill these; do not invent a trendy substitute

If the project already has theme tokens, CSS variables, or a design file, use those. If `PRODUCT.md` or `DESIGN.md` exists in the project, follow them.

- Component library: _未填写。若项目已有组件库，必须使用，只调 token，不要另起一套按钮、输入框、表格或标签。_
- Brand colors: _未填写。未填写时沿用项目已有主题变量；不要为了“好看”新造一套时尚配色，尤其不要退回奶油底+衬线+陶土色，或黑底+酸橙绿。_
- Chinese font: _未填写。未填写时优先用项目已有字体；否则用系统中文字体栈，不要擅自嵌入未授权的商用中文字体文件。_
- Latin / numeric font: _未填写。金额、编号和代码使用等宽数字（tabular nums）。_

Suggested system Chinese stack when the project has no font specified:

```text
"PingFang SC", "Hiragino Sans GB", "Noto Sans SC", "Microsoft YaHei", sans-serif
```

### Density: tables

- Use compact or middle density. Marketing-scale padding is wrong here.
- One primary table or detail canvas per view. Do not wrap each row in its own rounded, shadowed card.
- Sticky header. Text left-aligned; numbers, currency, and dates consistently right-aligned. Do not truncate account numbers or legal identifiers without a way to see the full value.
- Filters, search, and batch actions belong in a toolbar above the table, not in a hero.
- Status uses the component library's tags, not large gradient badges.
- Prefer row hover plus one light divider or border treatment — not zebra striping, a heavy grid, and shadows all at once.
- Empty and error states say what happened and what to do next.

### Density: forms

- Labels are consistent (above the field, or left-aligned in wide layouts if that is already the product pattern). Do not invent floating labels if the library does not use them.
- Group related fields. The primary action sits with the form; secondary or cancel is adjacent; destructive actions are separated.
- Errors appear next to the field and explain how to fix them.
- Do not use a full-bleed gradient submit button.

### Chinese typography

- Do not apply letter-spacing or tracking to Chinese text.
- Do not italicize Chinese for emphasis; use weight or a color from the token set.
- Body line-height for Chinese is typically 1.6–1.8, looser than Latin.
- In mixed Chinese and Latin, keep sizes visually even; do not let a Latin display face overpower the Chinese body.
- Chinese copy uses full-width Chinese punctuation. Sentence case for English fragments; no all-caps English eyebrows in a Chinese UI.
- For reading paragraphs, keep lines from getting very long. Tables and forms follow the density rules above, not marketing measure.

### Motion, decoration, and copy

- Motion only to show a state change the user caused (drawer, expand, toast, inline validation). No page-load staggered fade-up of table rows or cards.
- Spend boldness on hierarchy and the one thing that must be noticed (a warning, a pending amount, a primary action), not on decoration.
- Before finishing, remove one more decorative element (extra shadow, border, icon, or animation) that does not help the task.
- Name actions by what the user is doing: 「保存更改」not「提交」; in a Chinese UI prefer 「查询」over a generic “Submit” / “Search”. Keep the same word through the flow (「发布」, then「已发布」).
- Errors do not apologize and are not vague: say what went wrong and how to fix it.
- Use real field names. If production data is unavailable, use realistic sample data that is clearly sample data — no lorem ipsum, and no fake dashboard metrics presented as real.

### Platform and accessibility

This skill covers visual direction. For native platform APIs, Baseline, accessibility, and performance, follow `modern-web-guidance` when it is available.
