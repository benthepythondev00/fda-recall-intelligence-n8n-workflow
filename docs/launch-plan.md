# Launch week: FDA Recall Monitor with n8n, Slack, Google Sheets and a GitHub Action (github)

Date: 2026-12-17

## Day 1

- Engine job publishes `benthepythondev00/fda-recall-intelligence-n8n-workflow`, pushes the verified bundle, creates the `v1.0.0` release for the GitHub Action, reads back the raw README, workflow JSON, `action.yml`, runner, snapshot and examples, and records the asset through `ecosystem_dist.record_asset` and `organic.record_route`.
- Engine job adds repository topics for `n8n`, `n8n-workflow`, `fda`, `fda-recalls`, `openfda`, `product-recalls`, `compliance`, `apify`, `github-actions` and `workflow-automation`.
- Engine job pushes the FDA Recall Intelligence Actor query fix to the beta build tag, promotes it after the engine verification run, and records the live actor readback plus the live workflow run evidence.

## Day 2-3

- Engine job reads GitHub repository traffic (views, clones), stars, forks and release downloads for `fda-recall-intelligence-n8n-workflow`.
- Draft for Ben only: one short factual reply in an n8n community, compliance or supply-chain thread where someone asks for FDA recall monitoring or openFDA alerts, disclosing authorship and linking the repository. No unsolicited posts and no n8n template submission, since Ben skipped n8n template submissions on 2026-10-06.
- Engine job watches Apify Actor runs for `fda-recall-intelligence` and refreshes the real-run example and README run date after later successful runs.

## Day 4-7

- Engine job compares the Apify Actor run count for `fda-recall-intelligence` with the day 1 baseline (349 total runs, 11 total users, 0 monthly users, 27 successful runs in the last 30 days, 0 failures, 0 reviews on 2026-12-17) to check for referral runs.
- Engine job refreshes `data/actor.json` if Apify pricing or metadata drifts.
- Engine job answers any GitHub issue with setup problems and fixes the workflow JSON, runner or CSV output if a real import error is reported.

## Measure

- GitHub repository views: at least 50 by day 7
- GitHub clones and release downloads: at least 10 by day 7
- New Apify runs for `fda-recall-intelligence`: at least 1 attributable to the repository by day 7
- Workflow import or CLI failures reported: 0 unresolved by day 7
