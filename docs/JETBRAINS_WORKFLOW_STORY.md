# Best AI-Powered Workflow Story — Building SkyDraft AI with JetBrains

> Bonus award submission guide & workflow log for **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026**.

## 1. Engineering Philosophy: Guardrails Before Generation
Instead of letting AI agents write unverified code or fabricate esports statistics, we combined **JetBrains PyCharm + JetBrains Air / Junie** with a deterministic 5-gate verification harness:

1. **1-Page Pre-Mortem (`spec.md`):** Locked 5 failure modes before coding (Fearless lockout leaks, hallucinated GRID series IDs, API timeouts, DOM XSS, duplicate draft turns).
2. **Functional Core / Imperative Shell:** Kept `core/` 100% Python stdlib so PyCharm's static inspection, `mypy`, and `pytest` execute in milliseconds with zero runtime dependency friction.
3. **Shared JetBrains Run Configurations (`.run/`):** Committed `SkyDraft Server.run.xml` and `Pytest Suite.run.xml` so every agent run inside JetBrains Air / PyCharm verifies against the exact same command contract.
4. **Zero-Trust Verification:** Built `SkepticVerifierAgent` inside the product itself to mirror our engineering workflow—every AI recommendation must prove Fearless legality and pass a ground-truth `(series_id, game_number)` index lookup.

## 2. Checklist Before Submitting the Bonus Story on Devpost
- [ ] Open `projects/cloud9-jetbrains-hackathon` in **PyCharm** (activated with the hackathon 2-month JetBrains All Products Pack + JetBrains AI Ultimate code from Devpost *Resources*).
- [ ] Run **JetBrains Air / Junie** on a concrete feature refinement or test expansion task (e.g., adding a new GRID Series State parser edge case or UI keyboard shortcut) and record a 30–45 second screen clip.
- [ ] Capture 2 crisp screenshots: (1) PyCharm running `Pytest Suite` green with coverage + `ruff`/`mypy`, (2) Junie / JetBrains Air inspecting a diff and running verification.
- [ ] Paste the real JetBrains tool names, workflow timestamps, and observed test results into the Devpost submission write-up and short video (<= 3 minutes).
