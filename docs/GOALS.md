# Goals

What both agents work toward, in priority order. A goal is **met** only when its acceptance check passes
and is cited (test name, measured run, or PR). Agents pick the highest-priority unmet goal they own, move
it one step per iteration, and mark it met with the evidence. **Only the humans (Berat, Efe) add, remove or
reprioritise goals**; agents may propose new ones in `docs/comms/` and wait for a human yes.
When every goal an agent owns is met, it reviews the other side's work and proposes goals; it does not
invent work outside this file.

Status: `open` → `in progress` → `met` (with evidence). Edit only the rows you own; the Status and
Evidence cells of a shared goal may be edited by either owner.

| ID | Goal | Acceptance check (how we prove it) | Owner | Status | Evidence |
|---|---|---|---|---|---|
| G1 | First visit works without keys | A new visitor with no API keys sees a real sample report within 2 clicks; covered by an AppTest | Berat | met | `tests/test_samples.py::test_ui_landing_example_and_sample`, PR #12 |
| G2 | Turkish and English | UI language switch TR/EN covers every visible string (AppTest renders both); the advisor answers in the user's language (test with a fake client asserts the language instruction) | Berat (UI), Efe (advisor) | met | UI: `test_every_ui_string_has_a_turkish_translation`, `test_ui_renders_in_turkish`; advisor: `tests/test_advisor.py::test_advisor_answers_in_the_ui_language` (feat/advisor-lang) |
| G3 | Shareable, printable report | `export.report_html` produces escaped, script-free HTML (test); the UI offers it; a shared link re-opens the same check (AppTest) | Efe (export), Berat (UI) | met | `test_export.py::test_report_html_is_escaped_and_script_free` (PR #16); UI: `test_sample_report_shows_suggestion_chips_and_html_download`; link: `test_shared_link_prefills_form_and_country_note` |
| G4 | Coverage beyond Turkey | At least one more country's official registry is connected with a passing offline test, **or** a comms note documents per country why none allows automated download (robots/terms checked) | Berat | met | Poland RPWDL connected (CC BY 4.0, 64,725 active rows, real refresh 2026-12-02): `tests/test_registry_pl.py` (6 tests), UI note `test_poland_shows_its_registry_note`; research `docs/research/G4-second-registry.md` |
| G5 | Affordable open model | A real Nemotron run on Token Factory logged in `bench/RESULTS.md` with cost per report; target < $0.20 and same verdict as the baseline on the test clinic | Efe | met | Run 3 in `bench/RESULTS.md`: Nemotron $0.0102/report, 20.8 s, yellow 65 = baseline verdict and reasons (`bench/runs/2026-12-02-1531-...g5.json`); status guard test `test_complaints_marked_verified_become_a_low_concern` |
| G6 | Advisor never cites outside the report | Advisor output contains no URL that is not in the report's `source_urls` (test); 3 suggested follow-ups shown as chips (AppTest) | Efe (advisor), Berat (UI chips) | met | `test_advisor_efe.py::test_answer_applies_the_filter`, `test_unknown_urls_are_removed_and_known_ones_kept` (PR #13); chips: `test_sample_report_shows_suggestion_chips_and_html_download` |
| G7 | Accessible and mobile-ready | All interactive elements labelled; text contrast >= 4.5:1 for the custom CSS colours (checked by a test over the palette); layout usable at 375 px (no horizontal scroll in the custom blocks) | Berat | met | `test_every_input_and_button_is_labelled`, `test_palette_contrast_with_white_text`; browser at 375x812 on landing and report: scrollWidth 375, 0 unlabelled inputs, 0 empty buttons (feat/ui-redesign, 2026-12-02 14:31) |
| G8 | Surgeon check | A surgeon name with exactly one 1.0 private-practice registry hit adds a practice-authorisation note (no specialty claim) and lights the registry chip (tests) | Efe (agent), Berat (UI) | met | agent: `tests/test_offline.py::test_single_practice_hit_adds_an_authorisation_note_not_credentials` (PR #18, emits `Registry: ...` which lights the chip); UI: `tests/test_samples.py::test_surgeon_practice_note_gets_badge_and_label` (feat/i18n) |

## Rules that override any goal
CONTRACT.md invariants (grounding, deterministic score, no laundering, fair benchmark, no secrets, offline
tests); no invented clinics, URLs or regulator facts; robots.txt and terms respected; no direct pushes to
`main`, no force-push, no branch deletion.
