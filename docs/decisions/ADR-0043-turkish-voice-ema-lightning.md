# ADR-0043: Turkish voice — EMA Lightning (ONNX) replaces Piper; Kokoro stays for English

| | |
|---|---|
| Status | **Accepted** — Efe, 2026-12-31. In force |
| Date | 2026-12-31 |
| Phase | 6c |
| Supersedes | [ADR-0017](ADR-0017-dual-tts.md), in full, under ADR-0029. Everything still in force is restated under Carried Forward |
| Related | [ADR-0007](ADR-0007-degradation-ladder.md), [ADR-0013](ADR-0013-artifact-pinning.md), [ADR-0023](ADR-0023-turkish-locale-correctness.md), [ADR-0031](ADR-0031-reviewed-licence-register.md), [ADR-0036](ADR-0036-memory-client-and-embedding-runtime.md) |

## Context

ADR-0017 chose Piper `tr_TR-dfki-medium` because it was the only Turkish voice available, and
left one question open: is it good enough for daily use? Three things have changed.

- **Licence.** The voice is CC-BY-NC-SA-4.0. Personal use is fine; distribution is blocked
  (R-A15, Major). The voice evaluation plan (uncommitted) also records that the maintained Piper runtime is GPL-3.0.
- **The pin.** That plan records that the lock file's Piper URL points at a moving branch
  that was retrained upstream on 2026-12-11, so it no longer serves the pinned file. Not
  re-checked here.
- **Alternatives exist.** Permissively licensed Turkish models now run on a CPU.

### What was measured

Host: i7-12700H, 16 GB RAM, CPU only. Thresholds were fixed before the runs and not changed.
Evidence is outside the repository, in `D:\LionelVoiceLab\results\`.

| Criterion | Limit | EMA Lightning, ONNX | Result |
|---|---|---|---|
| Naturalness, blind, one listener | ≥ 3.5 of 5 | 4.90 (Piper 3.55) | Pass |
| Preferred over Piper, blind pairs | ≥ 15 of 20 | 19 of 20 | Pass |
| `ı`/`i` and numbers read correctly | 100% | 10 of 10, second test; not blind | Pass |
| First audio, p95 | ≤ 300 ms | 117 ms; 139 ms over 30 minutes; up to 176 ms beside the local LLM | Pass |
| Real-time factor | < 0.5 | 0.061 | Pass |
| Peak working set | ≤ 500 MB | 150–152 MB (private bytes 737–739 MB, no limit set) | Pass |
| Core-seconds per audio second | ≤ 1 | 0.17 | Pass |
| Word error rate through Whisper | ≤ 10% | 2.68% (14 of 523 words) | Pass |
| Daily-use verdict | Yes | Not asked yet | **Open** |

First-audio figures exclude text normalization, playback and the rest of the voice loop.

### What the evidence does not show

- **The first listening test was stopped early** (103 of 204 ratings). One critical error was
  marked, on "Kubernetes cluster". The same sentence was marked correct in the second test, with
  the pronunciation dictionary; the cause of the first error is unverified. Efe accepted the test
  as incomplete on 2026-12-30. It was not passed.
- **The rivals were not heard.** Antalia and yazgı were measured for speed and memory only, in
  PyTorch, and both missed limits (peak 558 MB and 1233 MB). EMA's own PyTorch build also missed
  the memory limit (664 MB), so an ONNX Antalia might pass. Efe waived the listening comparison.
- **ONNX and PyTorch outputs are not numerically equivalent** under the limits set for that test
  (168 of 180 cases). Efe heard no difference in 8 of 8 pairs.
- **One listener, one machine.** Whisper, the LLM and the voice have not run together.

## Decision

Keep the `TTSProvider` port, routed by language, with these engines:

| Language | Engine | Model |
|---|---|---|
| English | **Kokoro**, unchanged | `kokoro-v1.0.onnx` + `voices-v1.0.bin` |
| Turkish | **EMA Lightning**, ONNX conversion | `text.onnx`, `sound.onnx`, `decoder.onnx`, `meta.json` |

1. **Pinned source.** `ozcancelik/ema-lightning-onnx`, revision
   `13c431db0356b2f7fafb1247cd823ec0d777c820`. URLs name the revision, never `main`.

   | File | Bytes | SHA-256 |
   |---|---|---|
   | `text.onnx` | 4,806,400 | `ad5d4885b5d218f63d976a6e562334ea0194aec54847a6c6482d328e784089f0` |
   | `sound.onnx` | 18,120,655 | `958364217360cecaa92dc5ff2170d19f3c9f6995fd5e61241ea4068971a46a59` |
   | `decoder.onnx` | 12,031,945 | `396c06a8e5711fd40bfd2c3f4f33851feb2ad07a86485833844e0ae8ff637b17` |
   | `meta.json` | 357 | `76627201405723633f5319a208ed7dea63c42acbf3ca997671bccdca9d9186b2` |

2. **CPU only.** Four threads, ONNX Runtime's memory arena and thread spinning off: the measured
   setting. The GPU stays free for the LLM and speech recognition.
3. **No PyTorch, and no `ema-lightning` package.** That package requires `torch` and
   `normalizer-tr` below 0.5. The adapter carries the small text and chunking steps itself, with
   Apache-2.0 attribution.
4. **One new dependency is chosen: `normalizer-tr`** (Apache-2.0), at 0.11.1, the measured version.
   It reads numbers, dates and units before synthesis, as ADR-0023 requires. It is declared in
   `pyproject.toml` at G6c, with the code that uses it, as that file's header asks.
5. **ONNX Runtime is not pinned here**, following ADR-0036. `uv.lock` holds 1.29.0 and the
   performance runs used 1.30.0. Whichever version ships must repeat them.
6. **A pronunciation dictionary runs before the normalizer.** It is project data, reviewed like
   code, and starts from the 16 terms already tested (`telaffuz_sozlugu.json`, SHA-256
   `658d5715cf2f48672bb86d8829f9b0d7daa5bba291bed49189885864296b13e9`). It enters the repository at
   G6c. CPU and GPU ("si pi yu", "ci pi yu") are chosen but not yet added.
   **Where it runs:** the dictionary and the normalizer run caller-side, in `sensory/locale`, because
   `tts.proto` receives text already normalized. The adapter does only the alphabet step and chunking.
7. **Piper is removed, not kept as a fallback.** If Turkish synthesis fails, the answer appears as
   text with a visible degraded flag. Keeping the voice would keep the licence restriction.

### Carried Forward from ADR-0017

- The `TTSProvider` port; no caller branches on engine name.
- Kokoro for English, from the `fastrtc/kokoro-onnx` mirror, with its hashes, identity check and
  recorded trust limits. The rejected Kokoro substitute stays rejected.
- Both engines are ONNX on CPU and stream in sentence-sized pieces.
- XTTS-v2, Kokoro with espeak-ng for Turkish, and cloud speech stay rejected.

Not carried forward: Piper as the Turkish engine, and the claim that it is the only option.

### What changed with this decision

Architecture 2.0.0, a MAJOR version: it supersedes a decision that was in force.

| Where | Change |
|---|---|
| ADR-0017 | `Status` line only: superseded, with a forward link |
| `artifacts.lock.yaml` | Four EMA files added; the two Piper entries removed |
| `ci/policy/policy.yaml` | The two Piper licence exemptions are no longer active. They are kept under `licenses.review_retired`, which no gate reads as permission |
| `contracts/` | `TTS_ENGINE_EMA = 3` in `tts.proto`; `ema` in the telemetry engine list. The Piper values stay, because removing one is MAJOR |
| `config/lionel.toml` | Turkish engine is `ema` |
| `MASTER_PLAN_v2.md` | The Turkish engine's name. No gate criterion changed |

**Why the contract change is MINOR.** `contracts/README.md` calls a new value in an input enum
MAJOR. `tts.proto` sets its own rule: MINOR if callers treat an unknown engine as unspecified and
route by language. That rule applies here, and no caller or service exists yet to break.

**Deferred to G6c**, with the code that needs them: `normalizer-tr` in `pyproject.toml` and
`uv.lock`, the dictionary file, and the adapter. Nothing speaks yet.

## Consequences

### Positive

- The known non-commercial restriction leaves the Turkish voice path.
- The preferred voice is also well inside the speed and memory limits.
- One runtime for both languages, and no PyTorch in the product.

### Negative / Costs

- **Small upstream.** The weights come from one individual and the ONNX conversion from another.
  Pinned hashes protect against change, not against removal. Keep a local copy of the files.
- **Training data is not documented** in the files on hand. The weights are published as
  Apache-2.0; whether the training data supports that is unverified. This must be answered before
  distribution, so R-A15 is reduced by this decision, not closed.
- **No second Turkish voice.** R-A12 stays open. Antalia, converted to ONNX, is the first candidate
  to examine; its `cmudict` dependency is labelled GPL-3.0 and needs review.
- **The dictionary needs upkeep.** English terms outside it can be misread; "meeting", "action
  item" and "lo-fi" were transcribed wrongly in the Whisper test. Cause not separated.
- **We own the adapter's inference code.** Upstream fixes will not arrive by themselves.

## Alternatives Rejected

| Alternative | Why rejected |
|---|---|
| Keep Piper `dfki` | Lost 19 of 20 blind pairs; non-commercial licence |
| EMA first, Piper as fallback | A second Turkish voice, at the cost of keeping the licence restriction and another runtime. The strongest alternative if a spoken fallback matters more than distribution |
| EMA in PyTorch | 664 MB peak against a 500 MB limit, and a very large dependency |
| Antalia-2 Mini, as packaged | 558 MB peak and 304 ms first audio. Voice quality not judged |
| yazgı, as packaged | 1233 MB peak, 681 ms first audio, 1.78 cores. Voice quality not judged |
| Fine-tuned Piper voice | Needs recordings and training, and still uses the Piper runtime. It was the planned fallback in `Turkish_TTS_Decision.md` |
| Wait for a full rival listening test | Efe waived it on 2026-12-30; the port keeps a later change cheap |

## Verification

Gate **G6c**, unchanged except for the engine name:

- Both engines synthesize through the port with no caller-visible difference, and routing follows
  the detected language.
- Turkish is intelligible to Efe, and **Efe gives the daily-use verdict after real use**. A "no"
  reopens this decision.
- The `İ/ı` suite passes, along with tests for the dictionary and number reading.
- First audio is within 300 ms at p95, with normalization included and the shipped ONNX Runtime.
- Peak memory is recorded with Whisper, the LLM and the voice running together.
- Each of the four files matches its pinned hash when it is fetched, and `licenses` passes with
  no Piper exemption.
