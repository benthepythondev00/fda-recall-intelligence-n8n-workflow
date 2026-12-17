# Listing research: FDA Recall Monitor with n8n, Slack, Google Sheets and a GitHub Action (github)

Date: 2026-12-17
Store: github

## Search terms

- `fda recall n8n`: rank before: not found of 8 (GitHub repository search 2026-12-17; n8n template search `fda recall` returned `totalWorkflows: 1` and `fda` returned 1)
- `openfda n8n`: rank before: not found of 15 (GitHub repository search 2026-12-17; n8n template search `openfda` returned `totalWorkflows: 1`)
- `fda recall workflow`: rank before: not found of 4 (GitHub repository search 2026-12-17; n8n template search `recall` returned 5 workflows)
- `fda recall scraper`: rank before: not found of 12 (GitHub repository search 2026-12-17)
- `fda recall` in Apify Store: our Actor `benthepythondev/fda-recall-intelligence` rank before: not found in a full page of 100 (Apify Store API search 2026-12-17); `recall intelligence`: #84 of 100; `fda`, `openfda`, `food recall`, `drug recall`, `device recall` and `medical device recall`: not found of 100
- `fda recall n8n workflow`: target repository `benthepythondev00/fda-recall-intelligence-n8n-workflow` was free on 2026-12-17 (`gh api repos/benthepythondev00/fda-recall-intelligence-n8n-workflow` answered 404)

## Rivals

- [scrapers_lat/openfda-food-recalls-scraper](https://apify.com/scrapers_lat/openfda-food-recalls-scraper): "FDA Food Recalls Scraper - openFDA Enforcement API"; from $6.15 per 1,000 results on Free; 10 total users, 3 monthly users, 5.00 from 1 rating; leads with food-only recall filters, monitor mode and a detailed input table. No n8n workflow, GitHub Action or cross-run alert package.
- [inexhaustible_glass/fda-intelligence-scraper](https://apify.com/inexhaustible_glass/fda-intelligence-scraper): "FDA Intelligence: Recalls, Approvals & Adverse Events"; from $5.00 per 1,000 results on Free; 4 total users, 0 monthly users, 5.00 from 1 rating; leads with 8 FDA datasets (drug, device and food recalls, adverse events, labels, 510k, PMA). No workflow, Action or dedupe.
- [digivibetech/openfda-recall-enforcement-tracker](https://apify.com/digivibetech/openfda-recall-enforcement-tracker): "Fetch FDA drug, device and food recall enforcement reports from the official openFDA API. Filter by status, class, dates or free text. Optional monitor mode returns only new recalls. $0.0009 per recall."; $0.90 per 1,000 recalls fetched; 3 total users, 2 monthly users, no ratings; leads with low per-recall price and server-side monitor mode. No n8n workflow or GitHub Action.
- [datamole/fda-recalls-scraper](https://apify.com/datamole/fda-recalls-scraper): "Get FDA food, drug and device recalls with class, status, hazard (listeria, salmonella, allergens), undeclared allergen, states reached, UPC codes and the company announcement link"; from $10.00 per 1,000 results on Free; 1 total user, 1 monthly user, no ratings; leads with hazard, UPC and announcement fields. No workflow package.
- [n8n template 20611](https://n8n.io/workflows/20611-detect-recalled-shopify-products-with-cpsc-fda-openai-slack-and-google-sheets/): "Detect recalled Shopify products with CPSC, FDA, OpenAI, Slack, and Google Sheets"; free template, 5 views, created 2026-10-07; leads with Shopify catalog matching and OpenAI triage, needs Shopify, OpenAI and scraping keys.
- [n8n template 22972](https://n8n.io/workflows/22972-monitor-eu-eudamed-recalls-and-mdr-certificates-with-apify-openai-and-slack/): "Monitor EU EUDAMED recalls and MDR certificates with Apify, OpenAI and Slack"; free template, 0 views, created 2026-11-16; covers EU device recalls and certificates, needs an Apify token and an OpenAI key.
- [n8n template 23409](https://n8n.io/workflows/23409-monitor-french-product-recalls-with-rappelconso-gemini-google-sheets-and-gmail/): "Monitor French product recalls with RappelConso, Gemini, Google Sheets and Gmail"; free template, 5 views, created 2026-11-22; covers French RappelConso recalls and needs Gemini and Gmail.
- [n8n template 24741](https://n8n.io/workflows/24741-audit-medical-device-510k-clearance-claims-with-forms-and-openfda/): "Audit medical device 510(k) clearance claims with forms and openFDA"; free template, 0 views, created 2026-12-10; checks 510(k) claim forms, not recall monitoring.
- [PastLiiight/us-eu-recall-n8n-starter](https://github.com/PastLiiight/us-eu-recall-n8n-starter): "Free open-source CLI & n8n workflow to monitor US FDA food/drug/device recalls, FDA Warning Letters & EU Safety Gate alerts."; MIT; 0 stars, created 2026-12-17; leads with a 5-node n8n workflow for another paid Actor (`zhengheee/us-eu-product-recall-warning-unified`), a Python CLI and a $299/mo managed upsell. The workflow filters Class I and posts to a webhook, with no cross-run dedupe, local keyword or score filters, Google Sheets rows or GitHub Action.
- [furkanorbeyi/mcp-n8n-openfda-drug-recalls](https://github.com/furkanorbeyi/mcp-n8n-openfda-drug-recalls): drug enforcement Actor, MCP config and n8n template; no license file, 0 stars; leads with a drug-only API and n8n import. No date window, classification, intelligence score, dedupe or delivery.
- [mrdooter-ctrl/n8n-nodes-tallyhaus-recalls](https://github.com/mrdooter-ctrl/n8n-nodes-tallyhaus-recalls): community node for the Tallyhaus US product recalls feed (FDA, USDA, CPSC); MIT, 0 stars; leads with a single node and an n8n community-node install. No workflow package, digest, Sheets rows or dedupe.
- [omnilertlab/apify-data-workflows](https://github.com/omnilertlab/apify-data-workflows): n8n workflows, MCP configs and starter scripts for OmniLertLab Actors including FDA recalls; 0 stars; leads with a Class I guide and a $0.002 per item Actor. No dedupe or GitHub Action.

## Applied

- Title: `FDA Recall Monitor: n8n Workflow and GitHub Action`
- Repository: `benthepythondev00/fda-recall-intelligence-n8n-workflow` with tag `v1.0.0` so the GitHub Action is usable as `uses: benthepythondev00/fda-recall-intelligence-n8n-workflow@v1.0.0`
- Headline: Importable n8n workflow and GitHub Action that run the FDA Recall Intelligence Apify Actor, keep unseen FDA drug, device and food recalls for 30 days, filter by classification, keyword, firm and minimum intelligence score, send a digest to Slack and append flat rows to Google Sheets.
- Description: Leads with the concrete output (29 flat fields per recall including classification, recalling firm, product description, reason, initiation and report dates, distribution, quantity, event ID and intelligence score), both delivery paths (n8n and GitHub Action), 30-day recall-key dedupe, classification and minimum-score filters, Slack digest, Google Sheets rows, JSON and CSV output and dated Apify cost facts. The FAQ answers cost, dedupe, filters, credentials, empty runs and how the package differs from the Actor API and MCP.
- Why: The four n8n recall templates in the store cover Shopify, EU EUDAMED and French RappelConso recalls and need Shopify, OpenAI, Gemini or Gmail keys; the one openFDA template audits 510(k) claims and does not monitor recalls. The nearest GitHub workflow calls a different paid Actor, filters only Class I and has no dedupe, Sheets rows or Action. The FDA recall Actors return rows but ship no n8n workflow, GitHub Action, recall-key dedupe or severity digest. The target repository name was free on 2026-12-17.

## Feature baseline

- FDA recall fields with classification, firm, product, reason, dates and distribution: baseline (6 of 11 rivals); ours: yes, tested by `test_runner_parse_filters_and_sorting` and `test_committed_real_run_and_snapshot`
- No openFDA API key required: baseline (the four recall Actors read public openFDA and state no key); ours: yes, the Actor reads public openFDA and the package needs only an Apify token, checked by `test_docs_and_metadata`
- Scheduled execution: baseline (templates 20611, 22972, 23409 and the GitHub workflow packages); ours: yes, tested by `test_workflow_shape` and the Action cron example in the README
- Classification or severity filter: baseline (the four recall Actors and the GitHub workflow packages); ours: yes, tested by `test_code_node_harness` and `test_runner_parse_filters_and_sorting`
- Date window or server-side only-new monitoring: baseline (digivibetech, datamole, scrapers_lat monitor mode and PastLiiight); ours: yes, tested by `test_runner_build_input` and `test_code_node_harness`
- Keyword and firm filters: baseline (the four recall Actors); ours: yes, sent to the Actor, tested by `test_http_node_maps_inputs_to_actor` and `test_runner_build_input`
- Slack or webhook digest delivery: baseline (templates 20611, 22972 and PastLiiight webhook); ours: yes, configured in the workflow JSON and digest format tested by `test_code_node_harness` and `test_runner_format_digest`
- Google Sheets delivery: baseline (templates 20611, 23409 and the workflow packages); ours: yes, configured in the workflow JSON and covered by `test_workflow_shape`
- Cross-run recall dedupe with stable recall key for 30 days: differentiator (0 of 11 rivals); ours: yes, tested by `test_code_node_harness` and `test_runner_apply_seen`
- Minimum intelligence score filter: differentiator (0 of 11 rivals); ours: yes, tested by `test_code_node_harness` and `test_runner_parse_filters_and_sorting`
- GitHub Action with JSON, CSV and digest in the same package: differentiator (0 of 11 rivals); ours: yes, tested by `test_cli_against_mock_apify_endpoint_with_state` and `test_docs_and_metadata`
- Runs without Bright Data, Decodo, OpenAI, Gemini or Gmail keys: differentiator against templates 20611, 22972 and 23409 (0 of 11 workflow packages, 4 recall Actors also need no LLM key); ours: yes, checked by `test_docs_and_metadata` and `test_workflow_shape`
- Multi-dataset FDA coverage (adverse events, labels, 510k, PMA): differentiator (inexhaustible_glass); ours: missing (enforcement recalls only)

## AI search (GEO/AEO)

- "Is there an n8n workflow for FDA recalls?": answered by the README title, intro and FAQ "Is there an n8n workflow for FDA recalls?"
- "How do I monitor new FDA recalls in n8n?": answered by the README "Quick start in n8n" steps and the workflow sticky note "Start here"
- "How do I get Slack alerts for Class I FDA recalls?": answered by the README "Watch settings" classification row and FAQ "How do I get Slack alerts for Class I FDA recalls?"
- "Does the FDA Recall Intelligence Actor need an openFDA API key?": answered by the README FAQ and "Cost and data source" section
- "How much does the FDA Recall Intelligence Actor cost per run?": answered by the README "Cost and data source" section with dated Free plan event prices and the Actor page link
- "Can I run FDA recall monitoring from GitHub Actions without n8n?": answered by the README "GitHub Action" section, `action.yml` and FAQ
- "How does the workflow avoid duplicate FDA recall alerts?": answered by the README "Duplicate prevention" section and FAQ

## Rank after live

(day 7 and day 30 reads are appended here by the engine)
