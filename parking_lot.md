# Parking lot — claude-trajectory-eval

Ideas that surfaced during the v1 build. NOT in v1 scope. Do not build without deciding they are worth a new run.

- **LLM-judge scorer** (off by default, uses the user's own key) — a semantic "did the agent do the right thing" score to complement the deterministic ones. v2.
- **Red-team / adversarial-trajectory mode** — ASR-by-category on an agent (folds in the discarded standalone red-team idea from the scout run).
- **GitHub Action wrapper** — gate agent trajectories in CI. Cross-links to portfolio brief 03 (prompt-regression Action).
- **Web "drop your transcript" viewer** — for non-terminal users; same engine.
- **Cost estimate in dollars** — map token counts to a pricing table (cross-links to portfolio brief 06, the automation cost estimator).
- **Trajectory diff** — compare two runs of the same task side by side.

Product-creep tripwire (doctrine T11): the moment this grows accounts, billing, or multi-tenant storage it has stopped being a portfolio piece and become an app. Stop and park.
