# D-0039: The studio: the approved poem-studio design as a local web app that writes with Fanar-2-Diwan and weighs every bayt with the personal profile

- Status: accepted
- Date: 23 December 2026
- Decided by: Yahia asked for the design at 17:45, approved it, and asked for it to be built at 17:52. Claude chose the form under his standing permission (08:11).
- Recorded: 23 December 2026

## Context

The canvas "Khalīl — poem studio" (Design artifact, 23 Dec) shows the screen:
- a request form: meter, rawī, subject and bayt count;
- the poem, with each bayt's meter and rawī verdicts;
- "ميزان البيت": the selected bayt's reading and feet.

The pieces behind it already existed:
- `arabic_poetry.generation.fanar` writes a poem with the request's tags forced (D-0037, D-0038);
- the verifier judges it under the personal profile (D-0036).

`arabic_poetry.demo` is the formal demonstration service (08 §5, 06 §7). It serves the study's arms, and it refuses a verifier profile that is not frozen for scored use.

## Options

1. Bend the formal demo service to serve Fanar under the lenient profile.
2. A separate studio module:
   - a standard-library HTTP server on 127.0.0.1;
   - the design ported to a plain page;
   - Fanar writes, the verifier weighs.
3. A hosted web app.
4. A widget UI inside the Kaggle notebook.

## Decision

Option 2: `arabic_poetry.studio`, started with `python -m arabic_poetry.studio` from the repository root.

- **Model:** loaded with `fanar.load_pinned`, which checks every pinned digest. The notebook now uses the same function.
- **Requests:**
  - **Meters:** الطويل and الكامل, the two the rules cover.
  - **Rawī letters:** the 8 letters of the study's scope.
  - **Topics:** the model's 21.
  - **Bayts:** 2 to 8.
  - **Seed:** returned with the poem, so any poem can be written again.
  - **Poet and era:** the config's (Shawqi, الحديث).
- **Changes from the design:**
  - **Topic instead of subject:** the free-text subject became a topic list. The model reads only a topic tag (D-0037), and a subject box would suggest otherwise. An optional title stays, for the person alone.
  - **Session history:** the design's "recent requests" became this session's poems.
- **Guards:**
  - one poem at a time (429 when busy);
  - bodies over 4 KB refused (413);
  - JSON only (415);
  - every value validated (422);
  - a content security policy that allows only the page's own files and Google Fonts;
  - `Cache-Control: no-store` on every response;
  - nothing from the server becomes markup in the page.
- **Environment:** pinned in `tools/studio/requirements-studio.txt`: torch 2.11.0 CPU, the transformers 4.51.3 stack and CAMeL Tools 1.6.0, which accepts transformers 4.44 or newer.

## Why

- It runs on an ordinary CPU, with no hosting and no cost. On this workspace's two cores, poems of two and three bayts took 12 to 27 seconds to write in four runs, and under a second to weigh.
- The formal path stays strict. The studio's profile is the personal one, and the formal report schema still refuses that rule (D-0036).
- The page is the design Yahia approved, so what he showed is what runs.

## Why not

- Option 1: the formal service's refusals are the point of it (D-0034, D-0036). Serving the lenient rule through it would blur the formal and personal paths.
- Option 3: a public host needs a GPU or a queue, rate limits and abuse handling, and an account and a bill. The repository, the screenshot and a local run show the work.
- Option 4: a notebook widget is not a product screen, and it would need Kaggle to try.

## Revisit when

- Someone wants a public demo. Hosting, then a queue and abuse handling, come first.
- The rules gain a third meter or more rawī letters.
- Yahia's friend's marks show the verdicts the page shows are misleading.
- The studio is tried on Windows. It has run only on this Linux workspace so far.

## Amended 24 December 2026

D-0052 makes Claude the studio's poet, so the design's subject box is back for it, and the default start needs neither the
model nor CAMeL Tools. Fanar's studio, as decided here, is `--model fanar` (D-0058).
