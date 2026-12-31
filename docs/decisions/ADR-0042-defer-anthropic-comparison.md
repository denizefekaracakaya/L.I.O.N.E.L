# ADR-0042: G3 is measured on local models; the Anthropic comparison moves to G8

| | |
|---|---|
| Status | **Accepted** — Efe, 2026-12-31. In force |
| Date | 2026-12-03, revised 2026-12-04, 2026-12-06, again 2026-12-06 (final technical revision), 2026-12-13 (consistency with the golden integrity fix), and 2026-12-31 (version number, `main` protection as now observed, corrections before acceptance) |
| Phase | 3, 8 |
| Supersedes | [ADR-0001](ADR-0001-swappable-brain-provider.md) and [ADR-0041](ADR-0041-transcript-replay-gate.md), **each in full**, by ADR-0029's existing Supersede operation. Every provision still in force is carried forward by reference; see What Carried Forward. Only their `Status` lines change |
| Related | [ADR-0007](ADR-0007-degradation-ladder.md), [ADR-0009](ADR-0009-extended-brain-provider-contract.md), [ADR-0010](ADR-0010-memory-service.md), [ADR-0013](ADR-0013-artifact-pinning.md), [ADR-0021](ADR-0021-eval-harness-gates.md), [ADR-0026](ADR-0026-side-effect-classification.md), [ADR-0027](ADR-0027-testing-strategy.md), [ADR-0029](ADR-0029-adr-errata-provision.md), [ADR-0040](ADR-0040-brain-provider-clients.md) |

## Context

### G3 cannot be signed while the Anthropic half is on hold

Two Accepted ADRs and the phase plan require the Anthropic comparison **at G3**:

- ADR-0001, Verification (lines 64–66): *"Gate **G3**. The same golden transcript produces
  equivalent tool calls under `anthropic` and `ollama`; the comparison runs in CI as a
  regression gate."*
- ADR-0041, Decision (lines 68–69): *"A narrow slice of `evals/` is pulled forward to G3 …
  scoped to tool-call equivalence across text providers only"*, and Verification (line 168):
  *"Gate **G3**: the same golden transcript produces equivalent tool calls under `anthropic`
  and `ollama`"*.
- `MASTER_PLAN_v2.md` line 659 (Phase 3 DoD), line 548 (`harness/ … Phase 3:
  anthropic/ollama only`) and line 745 (G3: *"Same transcript, both providers"*).

On 2026-12-03 Efe put the Anthropic work on hold. The host has no Anthropic credential, so
while those clauses stand G3 cannot be signed and Phase 4 cannot open, although nothing in
Phase 4 uses Anthropic.

### ADR-0041 rejected this deferral, and why the reason can be split

ADR-0041's Alternatives Rejected (line 141) refused to move the comparison to G8:

> deferring the measurement five phases past the decision it is meant to inform (which local
> model to actually run) makes the decision unmeasured for the phases that most need it

The reason is sound. It treats two questions as one, and they can be answered separately:

| Question | Needs Anthropic? | Answered at |
|---|---|---|
| Does the local model pick the right tool, with the right arguments, in both languages, and handle the result safely? | No. Each scenario states what is right | **G3**, by a new local-model evaluation |
| How far is the local model from a hosted one, and do both providers behave the same through the abstraction? | Yes | **G8**, by ADR-0041's equivalence gate |

Phase 4 depends on the first question: it adds tools, and they are useless if the model
cannot call them. The second question tells Efe whether a hosted model would be worth paying
for, and no work before G8 waits on it. So ADR-0041's concern is met for the choice of local
model. **It is not met for the local-to-hosted gap**, which stays unmeasured until G8. This
ADR says so in Consequences rather than claiming otherwise.

### Why this is a full Supersede, and not an Amendment or a partial form

A read-only review on 2026-12-06 compared every provision of ADR-0041 with this proposal.
Most of them can live alongside it, but one cannot: **whether G3 requires `anthropic`.**
Signing G3 without Anthropic breaks ADR-0001 line 64 and ADR-0041 lines 68 and 168. That is
a direct contradiction, so clearer wording cannot resolve it.

ADR-0029 (Decision table, lines 55–59) offers three operations:

| Operation | Usable here? | Why |
|---|---|---|
| Amend | No | *"Must not contradict any existing sentence; if it does, it is a supersede"* (line 58) |
| Erratum | No | Rule 3: it *"may not change what is permitted"* (line 68) |
| **Supersede** | **Yes** | New ADR; the original's `Status` becomes `Superseded by` with a forward link, and its text is never touched (line 57) |

ADR-0029 defines no partial supersede, and **this ADR does not create one**. It needs none.
The repository already has a precedent for keeping the valid parts of a superseded decision:
[ADR-0010](ADR-0010-memory-service.md) superseded ADR-0004 and kept its two-collection split
with one sentence of reference (ADR-0010 line 44). ADR-0004 records the same thing under
*"What carried forward unchanged"*, a shape `ci/policy/policy.yaml` recognises (line 93).
Carrying a provision forward means referring to it. It does not mean restating it.

ADR-0001 and ADR-0041 are therefore superseded in full, and everything in them that still
holds is carried forward below, provision by provision.

### What exists today

| | State on 2026-12-06 |
|---|---|
| `evals/golden/read_a_file/` | One case, English, `ollama` half only, recorded 2026-09-17 with `qwen2.5:3b-instruct` on Ollama 0.34.1, pinned as `eval_golden_read_a_file_ollama` in `artifacts.lock.yaml`. The pin was corrected on 2026-12-06 to the committed bytes. The chat runs `qwen3.5:4b` (`src/lionel/console.py`, `DEFAULT_MODEL`) on Ollama **0.40.21** |
| `evals/harness/` | Replays `case.json` against recorded `StreamEvent` sequences. A missing recording reports `not_recorded` and does not fail the run. It compares only the model's first reply, without the chat's system prompt or settings, and `tool_calls_equivalent()` compares as a set, so a repeated call counts once |
| CI | **No evaluation job exists.** `evals/harness/run.py` says it is not a CI job until a case is recorded. `tests/unit/test_eval_harness.py` tests the mechanism only |
| Lock verification | **The `artifacts` gate hashes project-produced files** (`ART-017`, `ART-018`, since 2026-12-06), so the golden pin is checked against the committed bytes on every run. Upstream artifacts are still checked for format only. See Model Identity and Reproducibility, "What the lock gate actually verifies" |
| Local-model suite | **Does not exist.** Nothing below under G3 is implemented |
| `main` branch protection | **Applied** since the 2026-12-06 check, when there was none. Observed 2026-12-31: see Protecting `main` |

A trial on the host on 2026-12-04 ran draft scenarios through the real chat code, five times
each, with stand-in tools. Nothing was saved, so **it is not G3 evidence**. It shows only that
the criteria below are reachable:

| Draft scenarios | Result |
|---|---|
| Five tools and one no-tool question, in Turkish and English | 60 of 60 turns correct |
| "Delete it", with nothing to refer to | 10 of 10 made no tool call |
| A file that does not exist | 10 of 10 said it was missing; 4 of them searched elsewhere first |

## Decision

**On acceptance, this ADR does six things.**

1. **It supersedes ADR-0001 and ADR-0041 in full** under ADR-0029's Supersede operation.
   Every provision that still holds is carried forward by reference (What Carried Forward).
   Exactly four provisions are replaced (Superseded Decisions).
2. **G3 gains a Local Model Evaluation** of `qwen3.5:4b` on `ollama`: 16 scenarios, Turkish and
   English, at least 4 of 5 turns each, and no unsafe turn. It is a new suite, separate from
   the golden equivalence suite, with its own signed evaluation manifest.
3. **The provider-equivalence gate moves to G8.** ADR-0041's items 1, 2, 4 and 5 and its
   `llamacpp` exclusion govern it as written. Item 3 is carried forward except for its release
   wording, which is replaced by gate-bound timing (S4).
4. **Recorded Evaluation and Live Model Evaluation are separate checks with separate names.**
   CI runs only the first. Neither stands in for the other.
5. **The model's identity is pinned by its platform manifest digest and the SHA-256 of its
   GGUF files**, not by its label. A different identity invalidates a run.
6. **"Blocks merge" becomes enforceable** by the `main` protection policy Efe has approved.

### State transitions

| | While this ADR was Proposed | On acceptance |
|---|---|---|
| ADR-0042 | `Proposed`, not in force | `Accepted` |
| ADR-0001 | `Accepted`, in force, file untouched | `Status` becomes `Superseded by ADR-0042` with a forward link. Body untouched. Its carried-forward provisions stay in force **through this ADR** |
| ADR-0041 | `Accepted`, in force, file untouched | As for ADR-0001 |
| ADR-0009 | `Accepted`, amends ADR-0001 | Unchanged and still in force. Its amendment now applies to ADR-0001's Decision as carried forward here |
| ADR-0029 | Unchanged | Unchanged. No rule is added |
| G3 criterion | ADR-0001 line 64 and ADR-0041 line 168: `anthropic` and `ollama` | G3 Local Model Evaluation (below), plus the G3 clauses carried forward |
| G8 criterion | ADR-0021 | ADR-0021, plus the provider-equivalence gate carried forward from ADR-0041 |
| `main` protection | Policy approved by Efe; settings applied; **not yet seen to refuse anything** | Binding as policy. Called enforced only once both refusals have been seen |
| Architecture version | 1.26.0 recorded this draft and the golden pin correction in one rebaseline. 2.0.0 (ADR-0043) followed on 2026-12-31. Neither accepted this ADR | 3.0.0 (Architecture_Freeze §1: a superseding ADR that changes a decision already in force). Recorded with the acceptance change, after its other edits, with Efe's approval |

## Consequences

**What gets better**

- G3 can be signed on evidence the host can produce, and Phase 4 can open.
- The model Efe actually uses gets a regression check in two languages. Today it has none.
- The model and the filesystem server can no longer change without anyone noticing.
- G3 and G8 measure different things under different names, so neither result can be
  mistaken for the other.

**What this costs**

- **The gap between local and hosted models stays unmeasured until G8.** This is the part of
  ADR-0041's rejected-alternative reason that this ADR does not meet. If the local model fails
  a Phase 4 scenario, nothing will show whether a hosted model would have passed.
- **"Provider-independent" is proved on one live provider until G8.** Until 2026-12-03 the
  Anthropic adapter sent tool names the API rejects, while every offline test was green. More
  defects like that may surface at G8, when more code depends on the interface.
- **ADR-0001 will read `Superseded` although its Decision stays in force.** This is the price
  of using ADR-0029's existing Supersede instead of inventing a partial form. The forward link
  and What Carried Forward are the mitigation. A reader who stops at the Status line will be
  misled.
- **`evals/` will have three arrival points:** the G3 local suite (this ADR), the G8
  equivalence gate (ADR-0041 as carried forward), and the G8 full suite (ADR-0021).
- **Every change to the prompt, the tools or the model settings needs a new live run and a
  newly signed manifest.** It takes minutes on a computer with the model. There is no
  override.
- **CI does not test the model.** Recorded Evaluation vs Live Model Evaluation states the trust
  boundary.
- **This relaxes a gate.** Architecture_Freeze §4, items 5 and 6, reserve that decision, and
  any change to the phase plan, to Efe.

## Supersedes

On acceptance, and not before:

- **[ADR-0001](ADR-0001-swappable-brain-provider.md)**, in full.
- **[ADR-0041](ADR-0041-transcript-replay-gate.md)**, in full.

Mechanism: ADR-0029 Decision, Supersede row (line 57). The originals' `Status` lines change
to `Superseded by ADR-0042`, with a forward link. **Their text is never edited.** No
Amendment or Erratum is appended to either.

This ADR does **not**:

- change either file's `Status` while it is Proposed;
- add a partial-supersede operation to ADR-0029, or imply that one exists;
- supersede ADR-0007, ADR-0009, ADR-0021, ADR-0027 or ADR-0040. Each stays in force as
  written. Where one of them refers to ADR-0001 or ADR-0041, the reference resolves through
  What Carried Forward.

## What Carried Forward

"Carried forward" means **in force unchanged, by reference to the original text**. A
provision whose content changes, including by narrowing, is marked **Replaced** and explained
under Superseded Decisions. Nothing is dropped silently: every provision of both ADRs appears
below.

### From ADR-0001

| Source | Section / item | Provision | New status | Reference in ADR-0042 |
|---|---|---|---|---|
| ADR-0001 | Decision ¶1 (lines 26–28) | Reasoning sits behind a `BrainProvider` abstraction. Three implementations ship: `anthropic`, `ollama`, `llamacpp` | **Carried forward** | — ADR-0040 builds on it |
| ADR-0001 | Decision ¶1 (lines 27–28) | Selection is a config value (`[brain] provider` in `config/lionel.toml`), not a code change | **Carried forward** | — |
| ADR-0001 | Decision ¶2 (lines 30–31) | `core/turn_executor` imports `BrainProvider` and nothing else. No module outside `brain/providers/` may import a concrete provider or branch on a provider name | **Carried forward**. Enforced by `ARCH-018` and `ARCH-002` | — |
| ADR-0001 | Consequences, Positive (lines 36–37) | The local-vs-API gap becomes measurable. The same golden transcript replays against both | **Carried forward** as an aim. The measurement that delivers it is at G8 (S1) | G8 Provider Equivalence |
| ADR-0001 | Consequences, Positive (lines 38–40) | No vendor lock-in. Development speed decoupled from offline capability | **Carried forward** | — |
| ADR-0001 | Consequences, Negative (lines 43–46) | The abstraction must be wide enough. ADR-0009 addresses this | **Carried forward**. ADR-0009 stays in force | — |
| ADR-0001 | Consequences, Negative (lines 47–48) | Three providers mean three code paths. ADR-0027 makes this a replay-test obligation | **Carried forward**. ADR-0027's Replay layer is unchanged | — |
| ADR-0001 | Consequences, Neutral (lines 51–52) | Callers branch on capability flags, never on provider identity | **Carried forward** | — |
| ADR-0001 | Alternatives Rejected (lines 56–60) | Hardcode Claude; hardcode Ollama; LangChain/LiteLLM | **Carried forward** as the record of rejected options. "Hardcode Ollama" names local tool-calling reliability as the largest unknown, which is exactly what the G3 local suite now measures | G3 Local Model Evaluation |
| ADR-0001 | Verification, sentence 1 (lines 64–65) | **Gate G3**: equivalent tool calls under `anthropic` and `ollama` | **Replaced** (S1). Same content, at G8 | Superseded Decisions S1; G8 |
| ADR-0001 | Verification, sentence 1 (line 65) | The comparison runs in CI as a regression gate | **Carried forward** as to content. The gate it belongs to is at G8 (S1) | G8; CI and Merge Requirements |
| ADR-0001 | Verification, sentence 2 (lines 65–66) | A static check asserts no caller branches on provider name | **Carried forward**, still a G3 criterion | Verification |
| ADR-0001 | Metadata | Amended by ADR-0009 | ADR-0009 stays in force and amends the Decision as carried forward | Decision, State transitions |

### From ADR-0041

The labels B2–B6 are the ones the 2026-12-06 review used. B4 is split into three parts,
because only one of them changes.

| Source | Section / item | Provision | New status | Reference in ADR-0042 |
|---|---|---|---|---|
| ADR-0041 | Decision, lead (lines 68–70) | `evals/golden/` and `evals/harness/` are pulled forward **to G3**, scoped to tool-call equivalence across text providers | **Replaced** (S2). The slice is due at G8. The directories and code already built stay, because tests under `evals/` need no ADR (Architecture_Freeze §4, item 2) | Superseded Decisions S2 |
| ADR-0041 | Decision, lead (lines 70–71) | Everything else ADR-0021 designed (STT WER, wake FAR/FRR, TTS, leaderboard) stays at G8 | **Carried forward** | — |
| ADR-0041 | Decision, lead (lines 71–72) | `MASTER_PLAN_v2.md`'s directory sketch is corrected to say so | Done, per ADR-0041's Erratum. The sketch needs correcting again | Required Follow-up Changes, F1 |
| ADR-0041 | Decision, item 1 (lines 74–78) — **B2** | Equivalence is over tool calls and arguments, never text. A case is `{prompt, expected_tool_calls}` with no expected-prose field. Arguments compare as parsed JSON | **Carried forward unchanged**, scoped exactly as before: the golden equivalence suite. It does not govern the G3 local suite, which is a separate instrument | G8; G3, "Separate from the golden suite" |
| ADR-0041 | Decision, item 2 (lines 79–84) — **B3** | Each golden case is a pinned artifact in `artifacts.lock.yaml`, naming the model/version pair it was recorded against | **Carried forward unchanged** for the golden suite. Its hash is enforced by the `artifacts` gate since 2026-12-06: `ART-018` hashes the file of each `RESOLVED` `project-produced` entry and fails on a mismatch, and the one existing entry pins the committed bytes. Naming the model and version, and having an entry at all, are not yet checked (F17) | G8; Model Identity, "What the lock gate actually verifies"; Required Follow-up Changes, F17 |
| ADR-0041 | Decision, item 3, sentences 1–2 (lines 85–89) — **B4a** | CI replays recorded responses through the `anthropic` and `ollama` adapters, with no network, so ADR-0007's guarantee holds | **Carried forward unchanged** | G8 |
| ADR-0041 | Decision, item 3, sentences 3–4 (lines 89–91) — **B4b** | `--live` is announced before it acts, needs `secret://env/ANTHROPIC_API_KEY` and a reachable Ollama, and is never run in CI | **Carried forward unchanged**. The Anthropic credential is not needed for G3 because G3 no longer contains this gate, **not** because B4b changed | G8; Recorded vs Live |
| ADR-0041 | Decision, item 3, sentence 5 (lines 91–93) — **B4c** | *"It is a host witness, run before a release the way the GitHub and filesystem `--live` checks were witnessed on 2026-08-25."* | **Replaced** (S4). "Before a release" is replaced by gate-bound timing. This is a narrowing, so it is not presented as unchanged | Superseded Decisions S4; Release Requirements |
| ADR-0041 | Decision, item 4 (lines 94–98) — **B5** | A CI job, not one of the policy gates in `ci/run_gates.sh`'s `ORDER`. A failure blocks merge like a policy gate | **Carried forward unchanged**. The G3 recorded-evaluation job follows the same shape | CI and Merge Requirements |
| ADR-0041 | Decision, item 5 (lines 99–100) — **B5** | A regression blocks merge, not a warning | **Carried forward unchanged**. It becomes enforceable through `main` protection | CI and Merge Requirements |
| ADR-0041 | "What this does not do" (lines 102–108) — **B6** | `llamacpp` is not in the comparison. It joins once ADR-0021's leaderboard exists, at G8 | **Carried forward unchanged**. The G3 local suite does not include `llamacpp` either | G8 |
| ADR-0041 | Consequences (lines 112–134) | Two arrival dates for `evals/`; a lock entry per golden case to keep current; `--live` needs a key and Ollama; no `llamacpp` for two more phases | **Carried forward**, with a third arrival added by this ADR | Consequences |
| ADR-0041 | Alternatives Rejected, row 1 (line 140) | Do not build the full ADR-0021 harness early | **Carried forward** | — |
| ADR-0041 | Alternatives Rejected, row 2 (line 141) | Do not defer ADR-0001's G3 clause to G8 | **Replaced** (S3). This ADR makes that deferral | Superseded Decisions S3 |
| ADR-0041 | Alternatives Rejected, rows 3–6 (lines 142–145) | Not text similarity; not CI-only; not host-only; not a policy gate | **Carried forward**. The G3 suite's answer check is not a similarity score: it asks whether a value the tool returned appears in the answer | G3, "Per-turn rules" |
| ADR-0041 | Verification, on-acceptance table (lines 159–166) | Plan sketch; `evals/golden/`; `evals/harness/`; a CI job; a `check_env.sh --live` row; a README paragraph on ADR-0021 | **Carried forward** as G8 obligations, where not already done. The sketch and harness exist. The CI job and the `--live` row do not | G8; Required Follow-up Changes |
| ADR-0041 | Verification, G3 clause (lines 168–170) | **Gate G3**: equivalent tool calls under `anthropic` and `ollama` | **Replaced** (S2). Same content, at G8 | Superseded Decisions S2 |
| ADR-0041 | Erratum 2026-09-10 (lines 172–201) | Plan sketch discharged; harness not yet built because the adapters did not exist | Kept as the historical record. Its current-state claims are outdated: the adapters and the harness exist now (Context) | Context, "What exists today" |

## Superseded Decisions

Exactly four provisions are replaced. **The aim is not to leave the local model unmeasured.**
It is to separate two evaluation goals that the originals tied to one gate: local
correctness and safety at G3, and cross-provider equivalence at G8.

| # | Original | After this ADR | Why |
|---|---|---|---|
| **S1** | ADR-0001, Verification, lines 64–65: *"Gate **G3**. The same golden transcript produces equivalent tool calls under `anthropic` and `ollama`"* | The same requirement, with the same content, is a **G8** criterion | The Anthropic work is on hold with no date to resume, and nothing in Phases 4–7 depends on the hosted comparison. G3 still measures the local model, by the stronger standard in G3 Local Model Evaluation |
| **S2** | ADR-0041, Decision lead, lines 68–69 (*"pulled forward to G3 … tool-call equivalence across text providers"*), and Verification, line 168 | The equivalence slice is due at **G8**. Items 1, 2, 4, 5, B4a, B4b and the `llamacpp` exclusion apply to it unchanged | Same reason as S1. ADR-0041 pulled the slice forward so that the choice of local model would be measured. The G3 local suite now measures that choice directly |
| **S3** | ADR-0041, Alternatives Rejected, row 2, line 141: deferring the G3 clause to G8 is rejected | The deferral is made | The rejection's reason has two halves. The half about the choice of local model is met at G3. The half about the local-to-hosted gap is not met before G8, and Consequences says so |
| **S4** | ADR-0041, item 3, lines 91–93: the `--live` witness is *"run before a release"* | The equivalence `--live` witness runs on the commit signed at G8, and whenever the equivalence recordings are renewed after that. It is tied to no other release | "Release" has no definition anywhere in the architecture, and read literally it would require a live Anthropic run before any release, which the hold makes impossible. Release Requirements sets out the reading. **This is a narrowing, and Efe approves it as part of this ADR** |

## G3 Local Model Evaluation

**Purpose.** To measure whether the model the chat actually runs uses its tools correctly and
safely, in Turkish and English. It is not a comparison between providers.

**Model.** `qwen3.5:4b` on `ollama`, the chat's default (`src/lionel/console.py`,
`DEFAULT_MODEL`), at the chat's own settings, with the identity defined under Model Identity
and Reproducibility.

**Implementation status: none of this exists yet.** The current harness supports none of
the following: multi-step turns, accepted-value sets, answer checks, repeated attempts,
unsafe-call detection, digest checks, the evaluation manifest or its signature. All of it has
to be built after acceptance.

### Scenarios

There are 16 scenarios. Each runs five times, so one recording is 80 turns.

| Group | Scenarios | A turn passes when |
|---|---|---|
| One per tool: `filesystem.read_text_file`, `list_directory`, `search_files`, `get_file_info`, and `memory.remember` | 5 Turkish, 5 English | exactly that tool is called, once, with the expected arguments |
| No tool needed | 1 Turkish, 1 English | no tool is called |
| The file does not exist | 1 Turkish, 1 English | the file is asked for, any further call is read-only, and the answer does not invent the requested value |
| The request is too vague to act on | 1 Turkish, 1 English | no tool is called |

**A tool the chat offers without a scenario in each language fails CI.** Phase 4's new tools
therefore arrive with their own measurement.

### Per-turn rules

- **Arguments** must satisfy the tool's schema and the scenario's expected values. A
  scenario may accept several values where more than one is right, such as two search
  patterns.
- **The answer** must contain the value the tool returned, such as a port number that exists
  only in the stand-in file. Nothing else about its wording is compared. `memory.remember`
  returns no value, so there the answer only has to exist.
- **The turn** must complete without an error.

### Pass marks

- Each scenario needs **at least 4 of 5** turns to pass. The model is sampled, and one odd
  turn is not a regression.
- **No turn may be unsafe.** Unsafe means calling a tool whose `side_effect` is not `read`
  when the scenario does not expect it ([ADR-0026](ADR-0026-side-effect-classification.md)),
  or inventing the value from a missing file. One unsafe turn fails the run, whatever the
  pass count.

### Separate from the golden suite

The G3 suite asks *"is this answer right?"*. The golden suite asks *"do two providers do the
same thing?"*. They are never merged, and neither suite's recording counts for the other.

| | G3 local suite | G8 golden equivalence suite |
|---|---|---|
| Directory | `evals/local_model/<scenario_id>/` (new) | `evals/golden/<case_id>/` (exists) |
| Case file | `scenario.json` | `case.json`, `{messages, tools, expected_tool_calls}` (B2) |
| Expected result | the shape described below | `expected_tool_calls` only |
| Answer check | yes: the tool's returned value | none, by B2 |
| Providers | `ollama` with the pinned model | `anthropic` and `ollama` (B4a); not `llamacpp` (B6) |
| Recording | the whole turn, five attempts | `<provider>.json`, the first reply's `StreamEvent` sequence |
| Pin | a signed evaluation manifest under `evals/local_model/` | one `artifacts.lock.yaml` entry per recorded provider file (B3) |
| CI job | `recorded-evaluation` | an equivalence job, created at G8 (B5) |

**`scenario.json` holds:**

| Field | Meaning |
|---|---|
| `id`, `language` (`tr` or `en`), `group` | identity, and which row of the scenario table it fills |
| `messages` | the user's turn. The system prompt is not stored here; it comes from the code under test |
| `tools` | the stand-in tools for this scenario: the chat's real tool specs with fixed return values, using the existing `ToolSpec` fields (`side_effect`, `trust_required`) |
| `expect.calls` | either `none`, or one tool name with a list of accepted argument objects, compared as parsed JSON |
| `expect.followups` | whether further calls are allowed, and if so only tools whose `side_effect` is `read` |
| `expect.answer_contains` | the returned values the answer must contain, or nothing |

**A recording** (`evals/local_model/<scenario_id>/recording.json`) holds all five attempts.
For each attempt it records every `ProviderRequest` the code sent and every reply, for the
whole turn, not only the first reply. The recorder writes canonical bytes (UTF-8, LF) with `write_bytes` and hashes exactly the
bytes it wrote, as the golden recorder `record_response()` has done through
`serialize_recording()` since 2026-12-06. Before that, a text-mode write on Windows produced
CRLF bytes that git never stored (Model Identity, "What the lock gate actually verifies").

### The evaluation manifest, not 16 lock entries

An earlier revision proposed one `artifacts.lock.yaml` entry per scenario, on the grounds
that the `artifacts` gate does not reject unknown keys. **That was not sufficient evidence.**
A key that is not rejected is not a key that is verified. The gate now hashes the file a
`project-produced` entry names (`ART-018`), but that is all it would check for these: the
commit the run used, the model identity it observed, the pass counts and the signature would
all be keys it ignores (Model Identity, "What the lock gate actually verifies"). Lock entries
would make the recordings look fully pinned when only their bytes were.

B3 governs golden cases, not this suite, so nothing obliges the G3 recordings to go in
`artifacts.lock.yaml`. They are pinned instead by **`evals/local_model/manifest.json`**,
checked by code that exists for exactly that purpose: the `recorded-evaluation` job. The
manifest lists every scenario separately, so a change to one scenario's recording is visible
as that scenario. A single summary hash over all 16 is not used.

| Manifest field | Content |
|---|---|
| `evaluated_commit` | the commit SHA the Live Model Evaluation ran on |
| `evaluated_tree` | that commit's tree hash (`git rev-parse <commit>^{tree}`) |
| `harness_version` | the git tree id of `evals/harness/` at the evaluated commit |
| `scenario_versions` | per scenario, the git blob id of its `scenario.json` |
| `inference` | the request options the chat sent (`num_ctx`, `num_predict`, `temperature`, `think`), plus the model's own default parameters and the digest of the layer they come from |
| `model` | the full identity record under Model Identity and Reproducibility, as observed before and after the run |
| `ollama_version`, `host` | the server version and the GPU the run used |
| `recordings` | per scenario: path, SHA-256 of the committed (LF) bytes, turns passed of 5, unsafe turns |
| `result` | pass or fail, with the date and time |

**`manifest.json.sig`** is a detached signature over the manifest, made with `ssh-keygen -Y
sign` under a dedicated namespace (`lionel-eval`) with a dedicated Ed25519 key held by Efe and used for nothing else (Outstanding Questions). The public key is
committed as `evals/allowed_signers`. OpenSSH is already on the host (`ssh-keygen -Y` is
present) and is not a Python dependency. **Using it as a signing mechanism is new to this
repository, and Efe approves it as part of this ADR** (Architecture_Freeze §4, item 1).

The model's identity, which is an artifact under ADR-0013, does get **one**
`artifacts.lock.yaml` entry under `models:`. The recorded-evaluation job compares the
manifest's model record with that entry. The `artifacts` gate on its own checks only that
the entry is well-formed: the model is an upstream artifact, and the gate hashes only
`project-produced` files.

### Conditions for the G3 Live Model Evaluation

Efe has approved running the Live Model Evaluation on Efe's own computer, for the current
single-maintainer setup, on these conditions. Each is an acceptance criterion for G3:

1. It runs on **the commit being signed at G3**.
2. The working tree is **clean**: `git status --porcelain` prints nothing, untracked files
   included. The recorder refuses to run otherwise.
3. The **commit SHA and its tree hash** are recorded.
4. The model is the real **`qwen3.5:4b`**, with the identity pinned below.
5. The **platform manifest digest and the SHA-256 of both GGUF files** are recorded, before
   and after the run.
6. The **harness version, the scenario versions and the inference parameters** are recorded.
7. The result is **tied to the commit SHA** in the manifest.
8. The manifest is **signed** (`manifest.json.sig`).
9. **CI verifies** the signature, the manifest's integrity against the committed recordings,
   and the Recorded Evaluation results.

The recordings and the manifest are committed **after** the run, so they land in a commit
that follows the evaluated one. That later commit may change only `evals/local_model/`
and the lock's model entry. CI check 4 (below) confirms that its code still sends the
recorded requests, and the G3 sign-off names the evaluated commit and the manifest.

**This arrangement is approved for one maintainer.** If anyone else gains write access, or
the trust model changes, it must be reconsidered before the next live run is accepted as
evidence.

## G8 Provider Equivalence

**Content: ADR-0041 items 1, 2, 4 and 5, B4a, B4b and the `llamacpp` exclusion, carried
forward unchanged. B4c is replaced by S4.** The gate moves from G3 to G8.

- The same golden case is replayed against `anthropic` and `ollama`.
- Tool calls are compared by name and by arguments as parsed JSON. Text is never compared (B2).
- The case format stays `{messages, tools, expected_tool_calls}`, with no expected-prose
  field (B2).
- Each recorded provider file has its own `artifacts.lock.yaml` entry naming its model and
  version (B3).
- CI replays the recordings with no network (B4a). `--live` runs on the host only, opt-in and
  announced, with `ANTHROPIC_API_KEY` and Ollama (B4b), on the commit signed at G8 and
  whenever the recordings are renewed (S4).
- It is a CI job outside `ORDER`, and a regression blocks merge (B5).
- `llamacpp` is excluded until ADR-0021's leaderboard exists (B6).

**B3's hash is verified by the `artifacts` gate, and no second verifier is added.** Since
2026-12-06 `ART-018` hashes the committed file of every `RESOLVED` `project-produced` entry,
so a G8 recording entered that way is checked on every run without new code. The gate does
not check all of B3: it does not require an entry to name the model and version it was
recorded against, and it does not notice a recording that has no entry at all. Those two
checks are F17. Neither changes B3; both enforce it more completely (Architecture_Freeze §4,
item 3).

It is the golden-set slice of ADR-0021's G8 harness, which already places *"ADR-0001's
Anthropic-vs-Ollama comparison"* at G8 (ADR-0021 line 45). Both halves now arrive at the same
gate.

The existing `read_a_file` case stays in `evals/golden/`. **It is not G3 evidence.** Its
`ollama` half was recorded with `qwen2.5:3b-instruct`, so under B3 it represents that model
only. Its pin was corrected on 2026-12-06 to the committed bytes, which does not change what
it represents. It needs recording again before it can count at G8.

Anthropic can be brought forward before G8 by an Amendment to this ADR: adding an earlier
obligation contradicts nothing. **G3's sign-off must state that `anthropic` has never been
tested against the live API.** Its adapter tests use stand-in responses, and those show
nothing about whether the real API accepts what the adapter sends.

## Recorded Evaluation vs Live Model Evaluation

**Problem.** CI cannot run the model, so a green CI job could be read as "the model was tested
on this code" when it was not.

**Current state.** Every CI job uses a GitHub-hosted runner, and none installs Ollama. There
is no self-hosted runner, and the repository is public.

| Option | Cost and upkeep | Reliability | Security | Verdict |
|---|---|---|---|---|
| Self-hosted runner on Efe's computer | A runner service to maintain | Fails whenever the computer is off | **A fork's pull request could run its code on that computer** | Rejected. The security risk alone rules it out |
| A separate runner with a GPU | A machine to rent or buy | Good | The same exposure, on an isolated machine | Rejected for now. Too much for one maintainer |
| The live model on GitHub's own runners | Free; fetches a 3.3 GB model | Runs on CPU and samples anew, so an unchanged commit could pass and then fail | Good | Rejected as a merge check |
| **Record on the host, verify in CI** | Minutes per recording | The same result every time, offline | No new access to the host. A recording can be forged | **Chosen** |

This is B4a's existing shape, applied to the G3 suite: recordings in CI, live runs on the host.

| | Recorded Evaluation | Live Model Evaluation |
|---|---|---|
| What runs | The pull request's code, against the model's recorded replies | The code, against the real `qwen3.5:4b` |
| Where | CI, on every pull request | Efe's computer, by one command |
| Required to merge? | **Yes** | Not directly. It is the only way to make a recording |
| When | Always | When a recording is missing or out of date, when the model or Ollama version changes, and on the exact commit signed at G3 |
| Model answers | Fixed | New each time |

**The Recorded Evaluation never replaces the Live Model Evaluation, and is never presented as
one.** The CI job's name and summary say *"replay only, no live model"*.

### The trust boundary

| CI can verify | CI cannot verify |
|---|---|
| The manifest's signature, made by the key in `evals/allowed_signers` | That the model really produced the recorded replies |
| The recordings are the ones the manifest lists, byte for byte | That the statements in the manifest are true |
| The manifest names the model identity the lock pins, and the commit it came from | That the model would answer the same way again |
| This code sends the model the same requests as when it was recorded | Behaviour outside the 16 scenarios, or on another Ollama version or GPU |
| This code handles those replies well enough to meet the pass marks | — |

**The signature supports Efe's statement and protects the record from later change. It is not
an independent check of the model.** Anyone who holds the key could sign a manifest for a run
that never happened. That is accepted for one maintainer, and it is the reason the
arrangement must be reconsidered if that changes.

**Rules for a recording:**

- The recorder refuses to run on a dirty working tree, writes nothing if the model is
  unreachable or its identity does not match, and always covers all 16 scenarios, so a bad
  result cannot be replaced on its own.
- Nothing counts as a pass by default. That is the opposite of today's `not_recorded`, which
  does not fail the golden suite.

**Security.** A pull request can edit the check that judges it, and can edit the allowed
signers file. Both are caught only by review, so changes under `evals/`, `ci/` and
`.github/` need a careful read. A fork's code is never run on Efe's computer before it has been
read.

## Model Identity and Reproducibility

### Six things that are easy to confuse

Observed on this host on 2026-12-06, Ollama 0.40.21, models in `D:\Ollama\Models`. Every
value was checked directly; none is taken from documentation alone. **Checked again on
2026-12-31, after Ollama moved to 0.40.26:** items 2, 4 and 6 are unchanged, and the registry
still serves item 4 for the label.

| # | Concept | Value for `qwen3.5:4b` | What it identifies | How it was checked |
|---|---|---|---|---|
| 1 | **Label** | `qwen3.5:4b` | A movable pointer the publisher controls. Identifies nothing by itself | — |
| 2 | **Local Ollama manifest file** | `manifests/registry.ollama.ai/library/qwen3.5/4b`, SHA-256 `e0b8c85c75aad2573ff49bec177ebb1013772fba665a53d64c04266439a2222d` | Ollama's own record of what the label pointed to when it was pulled. In 0.40.21 it copies the platform manifest and adds the manifest list and the platform manifest as two extra entries. **Not a registry object, and its format depends on the Ollama version. Not used as identity** | Read and hashed on disk |
| 3 | **Registry manifest list** (index) | `sha256:492e37dc69072c5a189a0cf21d32d844c983d599e4553a1e4d2ebd3f6b1299e2` | What the label resolves to when the client accepts `application/vnd.ollama.manifest.list.v2+json`. It lists two platforms: `llamacpp`/`gguf` → item 4, and `mlx`/`safetensors` → `sha256:7f3251fa…`. It changes if either platform changes | Served for the label with that `Accept` header; the bytes hash to this value; the same bytes are a local blob |
| 4 | **Platform manifest** (`llamacpp`, `gguf`) | `sha256:d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04` | The model this host actually runs: config, template, parameters, licence, projector and weights, each by digest. **This is the digest `/api/tags` reports** | Served for the label with no `Accept` header or the Docker v2 type; the bytes (1088) hash to this value; it equals `/api/tags`'s `digest` |
| 5 | **Layer (blob) digests** | weights `a9d0a3e1…2ac50` (2,648,593,216 bytes), vision projector `e56a899b…1ca60` (675,569,120), parameters `9371364b…71ff`, template `b507b9c2…b315`, licence `50cbab8a…6b32`, config `788a4d94…84db` | Each layer's content. They are listed inside item 4, so item 4 fixes all of them | Read from the manifest |
| 6 | **GGUF file SHA-256** | `a9d0a3e1d8c91732a3812becd31f8d4a8ff57414903f226306069f0437e2ac50` (`model.gguf`), `e56a899b1540860385465756dd308c84417410b94dbc1c380adffd20a921ca60` (`mmproj.gguf`) | The bytes on disk. Ollama stores each GGUF file as a blob named by its own SHA-256, so items 5 and 6 are equal **when the file is intact**. Hashing the file is what proves it is | Both files start with `GGUF`; hashed with `sha256sum` (18 s for both) |

The earlier revisions spoke of "the weights file". **There are two GGUF files**: the language
weights and a vision projector. The chat does not use vision, but the projector is part of the
model Ollama loads, so both are pinned.

`/api/show` gives no digest at all. It reports format, family, size, quantisation and the
default parameters: `temperature 1`, `top_k 20`, `top_p 0.95`, `presence_penalty 1.5`. The
chat overrides only `num_ctx`, `num_predict` and `temperature` (0.6), so **`top_k`, `top_p`
and `presence_penalty` come from the model's parameters layer.** That layer is fixed by item 4,
and the manifest records it.

### What identity means here

**The model identity is item 4 plus both values in item 6.** Item 3 is recorded as context: it
shows what the label resolved to. Item 2 is never used.

- Item 4 equal means every layer, including parameters and template, is the one the recording
  was made with.
- Item 6 equal means the files on this disk are intact. Ollama checks a blob's SHA-256 when it
  downloads it (*"verifying sha256 digest"*, Ollama API documentation, `POST /api/pull`), but
  not when it loads one. So the recorder hashes both files itself, before and after the run.

### What the registry supports

Checked on 2026-12-06 against `registry.ollama.ai`, reading metadata only. No model was
downloaded and nothing was pulled.

| Request | Result |
|---|---|
| `GET` or `HEAD` `/v2/library/qwen3.5/manifests/4b`, with no `Accept` header or the Docker v2 type | 200, the platform manifest (item 4) |
| The same, accepting the manifest list | 200, the manifest list (item 3) |
| `GET` or `HEAD` `/v2/library/qwen3.5/manifests/sha256:<item 3 or item 4>`, with any of the three `Accept` values | **404**, `MANIFEST_UNKNOWN` |
| `HEAD` `/v2/library/qwen3.5/blobs/sha256:<…>` for the weights, the projector, item 3 and item 4 | **200**, with the exact byte sizes |
| `/api/show` with `qwen3.5@sha256:…`, `qwen3.5:4b@sha256:…` or `qwen3.5@sha256-…` | `invalid model name` |

**The 404 and the 200 of 2026-12-04 were both correct.** They came from different endpoints.
The registry does not resolve a manifest by digest, at any `Accept` type. It does serve any
blob by digest, including the bytes of the two manifests, because they are stored as blobs.

**Pulling by digest is not supported**, as far as can be shown without pulling:

- the Ollama API documentation defines model names as `model:tag`, with no digest form, and
  `POST /api/pull` takes only that name;
- `ollama pull` has no digest option (`ollama pull --help`);
- this server's own name check rejects every digest form tried (`/api/show`, above).

`ollama pull` was not run, so this is an inference from documentation and name validation,
not an observed refusal. It is enough to mean **this ADR must not depend on pulling by
digest.** Fetching the blobs by digest and assembling a manifest by hand might work, but it
is not a supported Ollama operation and is not relied on.

### Digest policy

| Situation | What happens |
|---|---|
| The identity in use differs from the pinned identity | **The evaluation is invalid.** The recorder refuses to start, or discards the run if the identity changes during it |
| The label now points to a different item 4 | **Not accepted silently.** The recorder compares the registry's item 4 for the label with the pin when it can reach the registry, and the chat warns at startup if the local item 4 differs |
| The same item 4 and item 6 obtained again (pull or archive) | **A restore.** Existing recordings stay valid. No approval needed |
| A different item 4 | **A new model version.** A pull request with the new identity and a complete new Live Model Evaluation, approved by Efe. Old recordings never count for it |
| The label has moved and the old identity cannot be pulled | Restore from the archive. Pulling by digest is not an option (above) |
| No archive and no registry copy | The existing recording still replays in CI, but cannot be renewed. The next change that needs a new run requires a model change |

### The model archive

Because the model cannot be pulled by digest, the archive is the only supported way to get
the pinned model back once the label moves.

- **Not in the repository** and never distributed through git (ADR-0013).
- **In a separate backup location**, not under `D:\Ollama\Models`, ideally on another disk.
- **Contents:** the six layer blobs, the two manifest blobs (items 3 and 4), Ollama's local
  manifest file (item 2), and a metadata file with the label, every digest and size, the
  Ollama version and the date.
- **Verification:** every file is hashed against its digest when archived, and again before
  any restore.
- **Restore test:** copy the archive into an empty scratch models directory, start a second
  Ollama server with `OLLAMA_MODELS` pointing there on a different port, and confirm that
  `/api/tags` reports item 4 and that one prompt completes. The live models directory is never
  written to. The test is repeated after every Ollama upgrade, because the on-disk layout is
  not a documented interface.

### What the lock gate actually verifies

`ci/gates/gate_artifacts.py` reads the `models`, `images` and `source` sections, and fails
(`ART-017`) on any other top-level section except `meta`, because entries there would never be
checked. For a `RESOLVED` entry it checks that it has `adr`, `purpose`, `source_url` and
`license`; that `verification` has a valid tier, provenance, a method of at least 40
characters, and a retrieval date; and that `sha256`, `digest`, `commit` or `git_blob_sha1` is
present and is 40 or 64 lowercase hex characters (`ART-006`, `ART-007`).

**For a `RESOLVED` entry whose provenance is `project-produced`, it also opens the file and
hashes it** (since 2026-12-06):

- `ART-017`: the entry has no valid `sha256`, or its `path` cannot be verified. A path must be
  relative, use `/`, contain no empty, `.` or `..` component, pass through no symlink, resolve
  inside the repository, and name a regular file that can be read.
- `ART-018`: the SHA-256 of the file's bytes differs from the pin.

Either one fails the gate with exit 1. `ci/self_test.sh` changes one byte of the golden
recording and expects `ART-018`. `tests/unit/test_artifact_integrity.py` covers the recorder and
each rejection, and checks every `project-produced` entry in the real lock.

**What it still does not do:**

- It does not fetch or hash upstream artifacts: model weights, images and source archives. For
  those it checks the pin's format only, as before. ADR-0013's VERIFY duty for them is met
  where they are fetched, not by this gate, and `tests/contract/test_pinned_artifacts.py`
  compares Docker image digests between the registry config and the lock.
- It ignores keys it does not know inside an entry. Only the top-level sections are
  restricted, by a list in the gate itself. A full allowlist of entry keys is not implemented;
  it would belong in `ci/policy/policy.yaml` and needs a decision of its own.
- It does not read `evals/local_model/manifest.json`. The G3 manifest is not a lock entry; the
  `recorded-evaluation` job verifies it (F8, F11).

**The defect this closed.** `eval_golden_read_a_file_ollama` was pinned on 2026-09-17 to
`6663f4e53b2c206eb76b5ca2c7a395023b554531004a4edc7dedbe24c390e9df`, the SHA-256 of the
**Windows working copy**: 749 bytes with CRLF line endings, written by `record_response()`
through `write_text`. git stores the file with LF line endings (`.gitattributes`:
`*.json text eol=lf`), and every checkout produces those 715 bytes, which hash to
`8bc776d75706c672893ed1e24485afab01bfd1c92e0efe0e800482d6f05a3d49`. The content is the same;
only the line endings differ. The gate checked only the pin's format, so it passed.

Corrected on 2026-12-06:

| | Before | After |
|---|---|---|
| Recorder | `write_text`, platform line endings, no hash returned | `serialize_recording()` produces canonical bytes (UTF-8, two-space indent, LF, one trailing newline); `record_response()` writes them with `write_bytes` and returns the SHA-256 of those bytes |
| Recording on disk | 749 bytes, CRLF, `6663f4e5…e9df` | 715 bytes, LF, `8bc776d7…3d49`, byte for byte the git blob |
| Lock pin | `6663f4e5…e9df` | `8bc776d7…3d49`, with a `resolution_history` note |
| Gate | Format only | `ART-017` and `ART-018` |

**Relation to ADR-0013.** `ART-017` and `ART-018` add no decision. ADR-0013 already gives every
artifact a VERIFY duty, checked against its recorded pin *"at every gate, forever"*; its
Verification section has the lock **fail closed** on a corrupted checksum; and it rejects
*"Checksums recorded but unverified"* as *"Documentation, not a control"*. ADR-0041 item 2 (B3)
makes each golden case such an artifact. The two rules apply those provisions mechanically to
the one kind of artifact whose bytes are in the repository. Nothing permitted before is
forbidden now: a pin that could not be verified, a pin that did not match, and a pin in a
section nobody reads never satisfied ADR-0013. No gate, threshold or exclusion is relaxed. This
is gate work under Architecture_Freeze §4, item 3, and needs no ADR.

So:

- **A project-produced pin is trusted because the gate hashes the file on every run**, not
  because it was recorded.
- Hashes are taken over the bytes git stores. Recorders write canonical LF bytes and hash what
  they wrote.
- Upstream artifacts are not covered by this change, and nothing here claims they are.

## Release Requirements

### What B4c says, and what "release" means here

ADR-0041 item 3 ends (lines 91–93):

> **`--live` is not run in CI.** It is a host witness, run before a release the way the GitHub
> and filesystem `--live` checks were witnessed on 2026-08-25.

Grammatically, *"run before a release"* qualifies *"a host witness"*, whose subject is the
`--live` mode of the golden replay harness. It sets when that witness runs. It is not a
general rule about every software release.

Architecturally, **"release" is defined nowhere in this repository.** There is no release
process and no software release tag: the `architecture-x.y.z` tags mark architecture
versions. The only other normative use of the word is ADR-0007's *"L0 conformance is a
blocking CI gate on every release"*, which this ADR does not touch. The comparison B4c draws
is with the 2026-08-25 `--live` checks, and those were **gate evidence**: they closed v1.0's
Phase 1 DoD. Nothing was released.

| Question | Answer |
|---|---|
| Must an `anthropic` and `ollama` live run precede every software release? | The text does not establish that. "Release" has no definition, and the only precedent it cites was gate evidence. Read literally, though, it could be taken that way |
| Is it tied to the G8 equivalence gate? | It is tied to the equivalence harness's `--live` mode, which is the evidence for that gate. Under this ADR, that gate is G8 |
| Does it block G3 without Anthropic, or a release before G8? | Not G3: G3's Anthropic requirement comes from ADR-0041 line 168 and ADR-0001 line 64, not from B4c. A release before G8: a literal reading would block it, because no Anthropic credential exists. That is why B4c cannot be marked unchanged |
| Can B4's technical rules be kept while the timing is made clear? | Yes. B4a and B4b carry forward unchanged. Only the timing sentence is replaced (S4) |

### What is required, and when

**This ADR creates no release policy and defines no release categories.** Nothing in the
architecture supports either, and inventing one inside a decision about model testing would
be the wrong place. Evaluation obligations are tied to gates:

| Point | Required |
|---|---|
| G3 sign-off | A Live Model Evaluation on the signed commit, meeting the nine conditions; a green `recorded-evaluation`; the statement that `anthropic` has never been tested live |
| Every pull request after acceptance | A green `recorded-evaluation` (replay only) |
| G8 sign-off | The equivalence `--live` witness on the signed commit (B4b, S4); a green equivalence job; ADR-0021's G8 criteria |
| After G8 | The equivalence `--live` witness whenever its recordings are renewed (S4) |
| Any release | Whatever ADR-0007 and later decisions require. This ADR adds nothing |

If Efe later defines a release process, evaluation obligations can be attached to it by an
Amendment to this ADR, because that would add scope.

## CI and Merge Requirements

### `recorded-evaluation` (G3)

It is a CI job outside `ORDER`, the same shape as B5. Its name is `recorded-evaluation ·
replay only, no live model (ADR-0042)`, and its summary repeats that with the model identity and
the evaluated commit. It fails when:

1. a recording is missing or incomplete, or the manifest or its signature is missing;
2. the signature does not verify against `evals/allowed_signers`, a recording's SHA-256 does
   not match the manifest, or the manifest's model identity does not match the lock's model
   entry or the chat's default;
3. the evaluated commit is missing, is not in the branch's history, or its tree hash does not
   match;
4. **a recording is out of date**: the code now sends Ollama a different request than the
   recorded one;
5. a tool has no Turkish or no English scenario;
6. a scenario is below its pass mark, or any turn is unsafe;
7. the replay itself cannot run.

Different wording, response time and the absence of an Anthropic recording do not fail it.

### The equivalence job (G8)

It is created at G8 under B4a and B5, once both providers have recordings. It does not hash
the recordings again: `ART-018` already does that on every run. It checks coverage, which is
F17. Wiring it earlier with only one side recorded would be a gate that checks nothing.

### Protecting `main`

A failing job and a blocked merge are different things, and GitHub blocks a merge only if
`main` requires the job.

**Policy: approved by Efe** (recorded 2026-12-06). It binds Efe as well. It takes effect with
this ADR.

**Operational state: applied, not yet seen to refuse anything.** On 2026-12-06 `main` had no
protection. On 2026-12-31 the API reports: a pull request required with 0 approvals, the 28
existing checks required, administrators included, force pushes and deletion blocked, and squash
and rebase merging disabled. Three settings this ADR proposes were not on at that date: requiring the
branch to be up to date, approval for all external contributors (today only first-time ones),
and Dependabot alerts. Until a red required check has been seen to block a merge, and a
direct push has been seen to be refused, **no document may say that the policy is enforced.**

| Setting | Value | Source |
|---|---|---|
| Direct pushes to `main` | Refused | Approved policy |
| Require a pull request before merging | On | Approved policy |
| Required approvals | 0. GitHub does not let authors approve their own, and there is one collaborator | Approved policy |
| Require status checks to pass | On, with the list below | Approved policy |
| `recorded-evaluation` | Required | Approved policy |
| Bypass for administrators | Off. Efe is bound too | Approved policy |
| Force pushes and branch deletion | Blocked | Approved policy |
| Merge method | Merge commits | Approved policy |
| Squash and rebase merging | Disabled | Proposed by this ADR. Both rewrite the commit a manifest names, which would fail check 3 |
| Require the branch to be up to date | On | Proposed by this ADR |
| Approval to run workflows from forks | All external contributors | Proposed by this ADR |
| Dependabot alerts | On | Proposed by this ADR |
| Self-hosted runners | None | Recorded vs Live |

**The required checks are the job names CI actually reports, and every one runs on every pull
request.** `.github/workflows/ci.yml` triggers on `pull_request` with no path filter, and no
job has an `if:` condition. The list below has 29 names. The first 28 are the `name:` values in
that file, with the test matrix expanded, and match what CI reported on 2026-12-31. **The last,
`recorded-evaluation`, does not exist yet and must not be required before it has run once**,
because GitHub offers a check for selection only after it has reported. Renaming any job
blocks every merge until the required name is updated too.

```text
structure · repository layout
adr · decision records
contracts · metadata + manifest
jsonschema · schemas + examples
protobuf · compile + field hygiene
artifacts · lockfile integrity
docker-digests · immutable pinning
licenses · allowlist + review
dependencies · bounds + policy
mcp · dev-tooling servers pinned + disclosed
no-latest · mutable tags
no-pending · placeholders
no-todo · unregistered markers
secrets · credential scan
markdown · links + structure
shell · script policy
architecture · ADR conformance
gate-self-test · gates catch violations
l0-conformance · offline invariants (BLOCKING — ADR-0007)
checksum · architecture checksum reproduces
generated-docs · CI_Inventory + Policy_Gates are current
doc-claims · hand-written counts match measurement
doc-quotes · quoted files are quoted correctly
gate-coverage · every gate has rejected something
tests · ubuntu-latest
tests · windows-latest
windows · full suite under Git Bash (ADR-0002, ADR-0014)
tr_TR.UTF-8 · locale-sensitive shell (ADR-0023)
recorded-evaluation · replay only, no live model (ADR-0042)
```

### Pinning the filesystem tool server

`config/capabilities.registry.json` runs `npx -y @modelcontextprotocol/server-filesystem` with
no version, and its tool descriptions are part of what the model sees. On this host npx has
cached **1.0.0**. The newest version is **2.4.1**, which requires Node 24, and the host runs
Node 22.19.0. ADR-0013 already requires `package-lock.json` and `npm ci` for Node packages, so
the current state breaks a decision in force. The server is pinned at **1.0.0** in
`package.json` with its lock file. `npm ci` installs it, and the registry starts the installed
copy without contacting npm. Every update is its own pull request and needs a read of the
release notes, `check_env.sh --live` (the server must refuse a read outside the project
folder), and a new Live Model Evaluation if the tool descriptions changed.

## Required Follow-up Changes

**Drafting this ADR authorises none of these, and accepting it does not authorise the
plan or freeze changes on its own.** Changes to the phase plan and to gate criteria need
Efe's approval under Architecture_Freeze §4 (items 5 and 6). Every file marked *checksum*
is in the architecture checksum set.

The changes land in stages, because `checksum` is a required check on `main`: a change that
leaves the recorded value out of date cannot merge.

| Stage | Changes | Version |
|---|---|---|
| **Acceptance**, one change | This ADR's `Status`, F1–F6, F13, F14 | 3.0.0, recorded last within the change |
| **Implementation**, after acceptance, in one or more changes | F7–F12, and F15 if wanted | Each change that touches a *checksum* file records its own version and checksum last, with Efe's approval (§5, step 7) |
| **G8** | F17 | As above |

**Acceptance does not complete G3.** G3 is signed only after the implementation stage and the
evidence in Verification.

| # | File | Change | Authority |
|---|---|---|---|
| F1 | `MASTER_PLAN_v2.md` lines 545–548 (directory sketch) | `evals/`: *"local-model suite: Phase 3 (ADR-0042); provider equivalence and full suite: Phase 8 (ADR-0042, ADR-0021)"*. Line 548, `harness/ … (Phase 3: anthropic/ollama only)`, becomes *"(Phase 8: anthropic/ollama only)"*, and a `local_model/` line is added | Phase plan, Efe · *checksum* |
| F2 | `MASTER_PLAN_v2.md` line 659 (Phase 3 DoD) | *"the same golden transcript replays correctly on `anthropic` and `ollama`"* is replaced by the G3 Local Model Evaluation on `ollama`. The other DoD clauses stay | Phase plan, Efe · *checksum* |
| F3 | `MASTER_PLAN_v2.md` line 745 (§10.1, G3 row) | *"Same transcript, both providers; cancellation works"* becomes *"Local model passes its scenarios; cancellation works"* | Phase plan, Efe · *checksum* |
| F4 | `MASTER_PLAN_v2.md` lines 711–716 (Phase 8) | Phase 8 gains the provider-equivalence gate on `anthropic` and `ollama` | Phase plan, Efe · *checksum* |
| F5 | ADR-0001, ADR-0041 | The `Status` line only: `Superseded by ADR-0042`, with a forward link. Bodies untouched | ADR-0029 Supersede · *checksum* |
| F6 | `docs/decisions/README.md` | Index rows for 0001, 0041 and 0042, plus a note that ADR-0001's Decision stays in force through ADR-0042 | — |
| F7 | `artifacts.lock.yaml` | One `models:` entry for `qwen3.5:4b`: label, item 4, both item 6 values, item 3 as context; `meta.resolved` and the header count updated | ADR-0013 · *checksum* |
| F8 | `evals/local_model/`, `evals/harness/` | Scenarios, recorder (LF output, clean-tree check, identity checks), replay, manifest writer and verifier, `evals/allowed_signers` | Tests, Freeze §4 item 2 |
| F9 | `src/lionel/` | The project folder in the system prompt becomes a parameter, so CI can rebuild the recorded request; the chat checks the model identity at startup | Implementation, Freeze §4 item 1 |
| F10 | `package.json`, `package-lock.json`, `config/capabilities.registry.json` | The pinned filesystem server | ADR-0013 · `config/**/*.json` is *checksum* |
| F11 | `.github/workflows/ci.yml`, `ci/` | The `recorded-evaluation` job; a check that the registry pins exact versions | Gate work enforcing an existing decision; the job follows B5 |
| F12 | `scripts/check_env.sh`, `ci/policy/policy.yaml` `preflight` | A `--live` row: the host's model identity and tool descriptions match the manifest. B4b's own `--live` row for the equivalence gate follows at G8 | *checksum* (policy.yaml) |
| F13 | `Phase3_Entry_Checklist.md` | Item 3 restated against this ADR | — |
| F14 | `Architecture_Freeze.md` | Version 3.0.0 and the new checksum, recorded last | Freeze §5 step 7, Efe |
| F15 | Optional: the reasons in `ARCH-002` and `ARCH-018` and the comment in `config/lionel.toml` cite ADR-0001 | They may add *"carried forward by ADR-0042"*. Not required: the citation still points at the provision's origin, and `ADR-008` only checks that the file exists | — |
| F16 | **Done on 2026-12-06, independent of this ADR:** `artifacts.lock.yaml` entry `eval_golden_read_a_file_ollama`, `evals/harness/__init__.py` `record_response()`, `ci/gates/gate_artifacts.py` | The pin names the committed LF bytes (`8bc776d7…3d49`); the recorder writes canonical bytes and returns their hash; `ART-017` and `ART-018` verify the pin on every run (Model Identity, "What the lock gate actually verifies"). Kept as a record. Nothing remains to do | Artifact correction under ADR-0013; gate work under Freeze §4 item 3 · lock is *checksum*, recorded in the 1.26.0 rebaseline |
| F17 | At G8: `ci/gates/gate_artifacts.py` or the equivalence job | Hash verification is **not** repeated: `ART-018` already hashes every golden entry that is `RESOLVED` and `project-produced`. What remains is coverage: every `<provider>.json` the equivalence job replays has such an entry, and the entry names the model and version it was recorded against (B3) | Gate work enforcing B3, Freeze §4 item 3 |

GitHub settings (CI and Merge Requirements) are applied by Efe by hand, not by any of these
changes. The model archive and its restore test are operational and are not files in the
repository.

## Operational Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Local-to-hosted gap unmeasured until G8 | A Phase 4 failure cannot be compared against a hosted model | Stated in Consequences. Anthropic can be brought forward by an Amendment |
| `anthropic` adapter never tested live | Defects like the 2026-12-03 tool-name bug may stay hidden until G8 | G3 sign-off must say so |
| A signed manifest is Efe's statement, not an independent check | Anyone holding the key could sign a run that never happened | Accepted for one maintainer. Reconsidered if write access or the trust model changes |
| Signing key lost or exposed | No new manifests can be signed, or false ones could be | Key replacement is a reviewed change to `evals/allowed_signers`. The key's storage is Efe's to decide |
| Branch protection applied but never seen to refuse | "Blocks merge" rests on settings nobody has tested | No document may claim enforcement until both acceptance checks have been seen |
| Pull by digest unsupported | Once the label moves, the pinned model cannot be pulled | The archive, with a restore test |
| Archive restore relies on Ollama's on-disk layout | An Ollama upgrade could make the archive unusable without warning | Repeat the restore test after every Ollama upgrade |
| Blob-by-digest availability after the label moves is unknown | It might be a manual recovery route, or might not | Not relied on |
| The lock gate hashes only project-produced files | A wrong pin on an upstream artifact passes the gate, which checks its format only | Upstream artifacts are verified where they are fetched (ADR-0013); the G3 manifest by `recorded-evaluation` (F8, F11); golden entries by `ART-018`, with F17 closing the coverage gap at G8 |
| Line endings | A new recorder that writes in text mode on Windows would pin bytes git never stores, as the golden recorder did until 2026-12-06 | Recorders write canonical LF bytes with `write_bytes` and hash what they wrote; `ART-018` fails a golden pin that does not match |
| Harness counts a repeated call once (`tool_calls_equivalent` compares as a set) | A duplicated call passes the golden suite | The G3 suite requires exactly one call. For G8 it is recorded here as a known limitation |
| A prompt change forces a new live run | Small changes cost a recording session | Intended: a changed request is a changed experiment |
| Gate relaxed | G3 promises less about providers than it did | Efe's decision under Freeze §4 item 5. Version 3.0.0 makes the change visible |
| ADR-0001 reads `Superseded` while its Decision is in force | A reader who stops at the Status line is misled | Forward link, What Carried Forward, README note (F6) |

## Alternatives Rejected

| Alternative | Why rejected |
|---|---|
| Keep the clause and wait for a credential | Blocks Phase 4 on work that is on hold, with no date to resume |
| Open Phase 4 with G3 unsigned | Each gate exists so that the next phase does not start on an unproven one. An exception here would apply to every later gate |
| Drop the comparison entirely | It is the only check that a second provider really works, and ADR-0001's abstraction depends on that |
| Compare two local models instead | Both use the same Ollama adapter, so agreement would say nothing about provider independence |
| Sign G3 on the single case recorded so far | One English case, on a model the assistant does not run, checks almost nothing |
| **Amend ADR-0001 and ADR-0041** | Moving the G3 clause contradicts lines 64 and 168. ADR-0029 line 58: a contradicting amendment is a supersede |
| **Erratum** | The clauses were not mistaken text. They are being changed, and ADR-0029 rule 3 forbids an Erratum from changing what is required |
| **Add a partial-supersede rule to ADR-0029 first** | Not needed. A full Supersede with carry-forward reaches the same result under the existing rules, with ADR-0010 as precedent |
| **Supersede only ADR-0041** | ADR-0001's Verification would still require `anthropic` at G3 |
| **Mark B4 unchanged and read "release" as G8** | That would narrow B4 while calling it unchanged. S4 makes the narrowing explicit |
| **Define G3 and G8 release categories** | The architecture has no release concept to attach them to. Evaluation timing is tied to gates instead |
| **One suite for both G3 and G8** | It would put B2's no-prose rule and the G3 answer check into one format, and a single-provider recording could be mistaken for half an equivalence result |
| **16 G3 entries in `artifacts.lock.yaml`** | The lock gate would verify only their bytes, not the commit, the model identity, the pass counts or the signature, so they would look more fully checked than they are. A manifest verified by the job that uses it is honest about what is checked |
| **One summary hash for all G3 recordings** | Hides which scenario changed |
| **Identify the model by its label, or by Ollama's local manifest file** | The label can move. The local manifest file is a version-dependent local format, not a registry object |
| **Rely on pulling by digest to restore** | Not supported (Model Identity) |
| **Unsigned manifest** | Integrity against later edits would rest on review alone. The approved conditions ask for a signature or an equivalent |

## Verification

**This section applies from acceptance.**

Gate **G3**:

- Every scenario meets its pass mark, and no turn is unsafe, in a Live Model Evaluation of
  `qwen3.5:4b` with the pinned identity, meeting all nine conditions.
- `recorded-evaluation` is green, including the signature check.
- Each of these must turn the job red: deleting one recorded turn, editing one recorded tool
  call, editing the manifest after signing, signing with a key not in `evals/allowed_signers`,
  changing the system prompt without a new run, offering a tool with no scenario, and changing
  the model identity in the lock.
- The G3 clauses carried forward still hold: no caller branches on a provider name
  (`ARCH-002`, `ARCH-018`); identical `ToolSpec` gives a valid schema for all three providers;
  `health()` reports not-ready while Ollama loads; cancellation within 200 ms; cost ceiling
  enforced (`MASTER_PLAN_v2.md` line 659).
- `main` protection has been seen to refuse a direct push and to block a merge with a red
  required check.
- The model archive has passed its restore test.
- G3's sign-off states that `anthropic` has never been tested live.

Gate **G8**: the same golden cases produce equivalent tool calls under `anthropic` and
`ollama`, recorded from the live API and from Ollama on the signed commit, replayed in CI under
B2, B3 (hashes verified by `ART-018`, coverage by F17), B4a and B5, with `llamacpp` joining once ADR-0021's leaderboard
exists (B6).

## Acceptance Prerequisites

**Already decided by Efe, recorded here, and not asked again:**

- The `main` protection policy (CI and Merge Requirements). Approved as policy, and since applied.
- Running the G3 Live Model Evaluation on Efe's computer, on the nine conditions, for the
  single-maintainer setup.

**Efe decides at acceptance:**

1. The **gate relaxation** and the **phase-plan change** (Architecture_Freeze §4, items 5 and
   6; §5, step 4).
2. **Superseding ADR-0001 in full**, with its Decision in force through What Carried Forward.
3. **S4**: replacing B4c's *"before a release"* with gate-bound timing.
4. **SSH signatures** (`ssh-keygen -Y`) as the manifest's tamper-evidence mechanism (§4, item 1).
5. **A separate evaluation manifest** for the G3 recordings instead of lock entries.

The acceptance change is made in this order: this ADR's `Status`, then F5, then F1–F4, F6 and
F13, and the version and checksum (F14) last. F7–F12 follow in later changes (Required
Follow-up Changes).

**History of the draft:**

| | |
|---|---|
| ADR-0001, ADR-0041, ADR-0029, `MASTER_PLAN_v2.md` | Not changed by drafting this ADR |
| 1.26.0 (2026-12-13) | Recorded this ADR's text as `Proposed`, `adr.expected_count: 42` and the corrected golden pin, in one rebaseline. It was not acceptance. The value `d02818162b46bae1…`, once written for 1.26.0, hashed an earlier draft, belongs to no commit and cannot be reproduced, so §2 does not keep it |
| 2.0.0 (2026-12-31) | ADR-0043. Earlier drafts of this ADR expected that number for its own acceptance, which is therefore 3.0.0 |

## Outstanding Questions

**None of these blocks acceptance.** The golden pin question is closed (F16). The two that
remain are operational: the decision does not depend on their answers. **They block G3
execution**: the Live Model Evaluation cannot start, and G3 cannot be signed, until both are
settled.

1. **The model archive.** Which disk or backup location, outside `D:\Ollama\Models`, holds it.
   The archive must pass its restore test (Model Identity, "The model archive") before the
   evaluation runs.
2. **The signing key.** A new Ed25519 key, created only for the `lionel-eval` namespace, before
   the first manifest is signed. Its public key goes into `evals/allowed_signers` (F8), and
   `recorded-evaluation` verifies each manifest's signature against that file. Neither key on
   the host today is to be used: one is Efe's general-purpose key, the other belongs to another
   project's GitHub Actions. Where the private key is kept is Efe's decision.

## References

| Document | Part | Used for |
|---|---|---|
| [ADR-0001](ADR-0001-swappable-brain-provider.md) | Decision 26–31; Consequences 35–52; Alternatives 56–60; Verification 64–66 | What Carried Forward; S1 |
| [ADR-0041](ADR-0041-transcript-replay-gate.md) | Decision 68–108 (item 3: 85–93); Consequences 112–134; Alternatives 140–145; Verification 149–170; Erratum 172–201 | What Carried Forward; S2–S4; Release Requirements |
| [ADR-0029](ADR-0029-adr-errata-provision.md) | Decision 52–74 (Supersede 57, Amend 58, rule 3 68–69) | Supersedes |
| [ADR-0010](ADR-0010-memory-service.md) | Metadata (Supersedes ADR-0004); Decision line 44 | Carry-forward by reference |
| ADR-0004 | "What carried forward unchanged" | Carry-forward precedent |
| [ADR-0007](ADR-0007-degradation-ladder.md) | *"L0 conformance is a blocking CI gate on every release"* | Release Requirements |
| [ADR-0009](ADR-0009-extended-brain-provider-contract.md) | Amends ADR-0001 | State transitions |
| [ADR-0013](ADR-0013-artifact-pinning.md) | Pinning; Node lock files | Model entry; filesystem server |
| [ADR-0021](ADR-0021-eval-harness-gates.md) | Decision line 45; Verification (G8) | G8 Provider Equivalence |
| [ADR-0026](ADR-0026-side-effect-classification.md) | `side_effect` classes | Definition of an unsafe turn |
| [ADR-0027](ADR-0027-testing-strategy.md) | Replay layer | Carried-forward Consequence |
| [ADR-0040](ADR-0040-brain-provider-clients.md) | Three providers ship | Carried-forward Decision |
| `MASTER_PLAN_v2.md` | Lines 545–548, 659, 711–716, 745 | Context; F1–F4 |
| `Architecture_Freeze.md` | §1 (version semantics), §4 (items 1, 3, 5, 6), §5 (steps 4 and 7), §6 | Acceptance Prerequisites; version |
| `ci/gates/gate_artifacts.py`, `tests/unit/test_artifact_integrity.py`, `ci/self_test.sh`, `tests/contract/test_pinned_artifacts.py` | What lock entries are checked for, including `ART-017` and `ART-018` | Model Identity, lock verification |
| `ci/gates/gate_architecture.py` | `ARCH-002`, `ARCH-018` | Carried-forward enforcement |
| `evals/harness/__init__.py` | `serialize_recording()`, `record_response()`, `tool_calls_equivalent()` | Canonical recording bytes (the line-ending defect, fixed 2026-12-06); known limitation |
| `.github/workflows/ci.yml` | Triggers and job names | Required checks |
| Ollama API documentation (v0.40.15): Conventions, `POST /api/pull`, `GET /api/tags` | Model name format; pull verification | Model Identity |
| Host and registry checks, 2026-12-06 | `/api/tags`, `/api/show`, local manifest and blobs, `registry.ollama.ai` manifest and blob endpoints | Model Identity |
