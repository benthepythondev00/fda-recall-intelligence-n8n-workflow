# FDA Recall Monitor: n8n Workflow and GitHub Action

An importable **n8n workflow** and matching **GitHub Action** that run the [FDA Recall Intelligence](https://apify.com/benthepythondev/fda-recall-intelligence) Apify Actor on a schedule, keep unseen FDA drug, device and food recalls for 30 days, filter by classification, keyword, firm, lookback window and minimum intelligence score, send a digest to Slack and append flat rows to Google Sheets. It is built for compliance and quality teams, pharmacies, hospitals, distributors, food and medical-device suppliers, insurance and legal researchers, and analysts watching openFDA enforcement records.

The workflow calls the Apify Actor with one API token. It needs no openFDA API key, no login, no cookie, no LLM provider key and no database. If no recall is new, the Code node returns no items and the Slack and Sheets nodes are skipped.

## What is in this repository

- `workflows/fda-recall-monitor.json`: importable n8n workflow with sticky notes, a Set node for every watch setting, an HTTP Request to the Actor run-sync endpoint, a Code node with classification, date and minimum-score filters, 30-day recall-key dedupe, flat recall rows, a digest builder, a Slack digest node and a Google Sheets append node.
- `action.yml` and `scripts/run_fda_recalls.py`: composite GitHub Action and standard-library Python CLI that run the same Actor, filter and dedupe rows, write a JSON array, a flat CSV and a plain-text digest.
- `examples/raw-run.json`: five raw rows returned by the Actor logic against openFDA on 17 December 2026 for Class I food recalls initiated between 18 October 2026 and 17 December 2026.
- `examples/real-run.json`: the five normalized recall rows written from that run: recall numbers `H-0230-2027`, `H-0246-2027`, `H-0247-2027`, `H-0240-2027` and `H-0241-2027`.
- `examples/input-real-run.json`: the input used for that run.
- `data/actor.json`: snapshot of the public Apify Store metadata and current pricing, checked by `scripts/generate_snapshot.py --check`.
- `tests/`: offline tests for the workflow JSON, the Code node logic, the runner CLI, the mock Apify endpoint, the real-run fixtures and the published bundle.
- `docs/listing-research.md` and `docs/launch-plan.md`: listing research and launch notes.

## Quick start in n8n

1. Create an n8n **HTTP Request** credential of type **Header Auth**. Set the header name to `Authorization` and the value to `Bearer YOUR_APIFY_TOKEN` (the full header looks like `Authorization: Bearer YOUR_APIFY_TOKEN`). Never paste a token into the workflow JSON.
2. In n8n, create a new workflow, choose **Import from File** and select `workflows/fda-recall-monitor.json`.
3. Open **Set watch settings** and edit the values. The defaults watch all product types, request up to 25 recalls, use a 30-day recall-initiation window, keep all scores and leave a Slack webhook placeholder.
4. Select your Header Auth credential on **Run FDA Recall Intelligence**.
5. Replace the Slack webhook URL in **Set watch settings** and the Google Sheet ID on **Append to Google Sheets**. Disable either destination node if you only need one.
6. Click **Execute workflow** once to confirm rows, then activate **Daily schedule**.

If no recalls are returned, or every recall key was seen in the last 30 days, the Code node returns no items and the Slack and Sheets nodes are skipped.

## Watch settings

| Setting | Default | What it does |
|---|---|---|
| `productType` | `all` | Recall product type: `all`, `drug`, `device` or `food`. |
| `classification` | empty | Comma-separated classes to keep, for example `Class I` or `Class I, Class II`. Empty keeps every class. |
| `keywords` | empty | Comma-separated words matched in the product description by the Actor, for example `salmonella, insulin`. Empty keeps all products. |
| `firmName` | empty | Optional recalling firm or manufacturer substring, for example `Pfizer`. Empty keeps all firms. |
| `lookbackDays` | `30` | Days before today for the recall-initiation date window. Accepts 1 to 3650. The workflow sends `dateFrom` and `dateTo` (UTC dates) to the Actor. |
| `maxResults` | `25` | Maximum recall rows the Actor returns, 1 to 1000. This is also the per-run result cap for billing. |
| `includeIntelligenceScore` | `true` | Keep the 0 to 100 intelligence score field. Disable only if you do not sort or filter on score. |
| `minIntelligenceScore` | `0` | Keep only recalls at or above this score. `0` keeps all. `80` keeps stronger-scored recalls. |
| `dedupeDays` | `30` | Days a seen recall key stays in n8n workflow static data before it may alert again. |
| `slackWebhookUrl` | placeholder | Slack incoming webhook used by **Send Slack digest**. |

The workflow sends `productType`, `classification`, `keywords`, `firmName`, `dateFrom`, `dateTo`, `maxResults` and `includeIntelligenceScore` to the Actor input schema. Classification, date and minimum-score filters also run in the Code node after the Actor saves rows, so an empty or stale Actor response cannot produce an old alert.

## Output fields

The workflow and CLI turn each Actor recall row into one flat record for Google Sheets, JSON and CSV:

| Field | Example |
|---|---|
| `product_type` | `food` |
| `product_description` | `Aroma Joe's Sausage Cheddar - Sausage Egg and Cheddar Cheese on Buttermilk Biscuit, 24 count case of 6.25 oz. individually wrapped sandwiches, Net Wt. 9.38 LB, Item #: 7093747, ...` |
| `classification` | `Class I` |
| `status` | `Ongoing` |
| `recalling_firm` | `SK Food Group` |
| `city` | `Tolleson` |
| `state` | `AZ` |
| `country` | `United States` |
| `postal_code` | `85353-3144` |
| `reason_for_recall` | `Product contains biscuits that were recalled by the supplier due to potential Listeria monocytogenes contamination` |
| `recall_number` | `H-0247-2027` |
| `recall_initiation_date` | `20261111` |
| `recall_date` | `2026-11-11` |
| `report_date` | `20261209` |
| `termination_date` | empty or the Actor value |
| `distribution_pattern` | `One distributor in VA` |
| `product_quantity` | `4,812 cases (115,488 sandwiches)` |
| `event_id` | `100349` |
| `voluntary_mandated` | `Voluntary: Firm initiated` |
| `initial_firm_notification` | `E-Mail` |
| `code_info` | `Internal Lots: WO0287126S10, WO0292195S10 Customer Lots/Best By: 11/14/2026, 02/13/2027` |
| `center_classification_date` | `20261201` |
| `more_code_info` | empty or the Actor value |
| `brand_name` | empty or the Actor value |
| `generic_name` | empty or the Actor value |
| `manufacturer_name` | empty or the Actor value |
| `intelligence_score` | `85` |
| `source` | `fda-recall-intelligence` |
| `recall_key` | `H-0247-2027` |

Rows are sorted by intelligence score descending, then recall-initiation date descending, then recall number, so the most serious recent recalls appear at the top of the digest. The Actor `no_results` marker and rows without a recall number, event ID or product description are dropped. Duplicate recall keys in the same response are removed.

The Slack digest lists each new recall with its class and score, recalling firm, recall number, product type, product description, reason, status, initiation and report dates, distribution pattern and the attribution line `Powered by https://apify.com/benthepythondev/fda-recall-intelligence`.

The intelligence score is the Actor's transparent 0 to 100 rating: classification severity up to 50 points (Class I > Class II > Class III), recency up to 25 points, distribution scope up to 15 points and ongoing status up to 10 points.

## Duplicate prevention

The n8n Code node stores seen recall keys in workflow static data for 30 days. A recall key is the recall number, or `event_id:product_type:recall_initiation_date:product_description` when the recall number is empty. A daily schedule therefore alerts on each recall once and prunes older keys automatically.

The GitHub Action and CLI store the same keys in `state_path` when `only_new` or `--only-new` is enabled, so cache, commit or upload that file between scheduled runs to keep dedupe working.

## GitHub Action

The same repository ships a composite GitHub Action for scheduled or CI runs without n8n:

```yaml
name: FDA recall monitor

on:
  schedule:
    - cron: "0 8 * * *"
  workflow_dispatch:

jobs:
  fda-recalls:
    runs-on: ubuntu-latest
    steps:
      - uses: benthepythondev00/fda-recall-intelligence-n8n-workflow@v1.0.0
        with:
          apify_token: ${{ secrets.APIFY_TOKEN }}
          product_type: "food"
          classification: "Class I, Class II"
          keywords: "salmonella, listeria"
          firm_name: ""
          lookback_days: "30"
          max_results: "25"
          min_intelligence_score: "80"
          only_new: "true"
          state_path: "fda-recalls-seen.json"
          dedupe_days: "30"
          output_path: "fda-recalls.json"
          csv_path: "fda-recalls.csv"
```

The Action writes the JSON array to `output_path`, the flat CSV to `csv_path` and exposes four outputs: `count`, `digest`, `output_path` and `csv_path`. Use the digest in a Slack or email step. Persist `state_path` with `actions/cache` or `upload-artifact` when you enable `only_new`.

Run the same runner locally with Python 3.9 or newer:

```bash
APIFY_TOKEN=your_token python3 scripts/run_fda_recalls.py \
  --product-type food \
  --classification "Class I" \
  --keywords "salmonella, listeria" \
  --firm-name "" \
  --lookback-days 30 \
  --max-results 25 \
  --min-intelligence-score 80 \
  --only-new \
  --state-path fda-recalls-seen.json \
  --output fda-recalls.json \
  --csv-output fda-recalls.csv
```

Add `--probe` to mark live QA requests with `X-IE-Probe: 1`, `--today 2026-12-17` for a deterministic date window, `--lookback-days 0` to disable the date filter, and `--dry-run` to print the Actor input and filters without making a request.

## Cost and data source

The workflow, Action and runner code are MIT licensed and free. FDA Recall Intelligence pricing checked on 17 December 2026 from [the Actor API and Store page](https://apify.com/benthepythondev/fda-recall-intelligence):

- **Free plan event prices:** `$0.00005` per run start and `$0.05` per saved recall row (`$50` per 1,000 recalls). Lower plan tiers in the public price snapshot are `$0.045` (Bronze), `$0.0425` (Silver) and `$0.04` (Gold) per row.
- **Store page display on 17 December 2026:** from `$40.00` per 1,000 results.
- **Empty runs:** a run with no saved rows charges only the start event.
- **Scheduled cost control:** a scheduled run pays for every row the Actor saves, including rows dropped by the local 30-day dedupe. Keep `lookbackDays` and `maxResults` small for daily runs, or run weekly with a wider window. A 30-day daily run that fetches the same 25 recent recalls each day would cost about `$1.25` per run plus the start event before platform usage.

The Actor reads the public [openFDA enforcement API](https://open.fda.gov/apis/) endpoints for drug, device and food recalls. It needs no openFDA API key. The [openFDA terms page](https://open.fda.gov/terms/) says: "Unless otherwise noted, the content, data, documentation, code, and related materials on openFDA is public domain and made available with a Creative Commons CC0 1.0 Universal dedication." Standard openFDA limits without a key are 240 requests per minute and 1,000 requests per day per IP address, per [openFDA authentication documentation](https://open.fda.gov/apis/authentication/). The Actor sends one request per product type per run.

openFDA data can lag publication and may contain errors or incomplete records. Rows are for monitoring and research; do not rely on openFDA to make regulatory, clinical or customer-safety decisions without verifying the record with the FDA or the FDA's recall notices. Check [the Actor page](https://apify.com/benthepythondev/fda-recall-intelligence) and the [Apify pay-per-event docs](https://docs.apify.com/platform/actors/monetize/pay-per-event) before your first paid run.

## How it compares

Prices and facts were read from each linked page on 17 December 2026.

| Option | Price | What it is | Workflow fit |
|---|---|---|---|
| This workflow and Action | MIT code; Actor `$0.00005` per start plus `$0.05` per recall row on Free | Importable n8n workflow and GitHub Action around the FDA Recall Intelligence Actor with 30-day recall-key dedupe, class and score filters, Slack digest, Google Sheets, JSON and CSV | Import one file or use one Action; no LLM, Bright Data or Decodo key |
| [scrapers_lat/openfda-food-recalls-scraper](https://apify.com/scrapers_lat/openfda-food-recalls-scraper) | from `$6.15` per 1,000 results on Free; 5.00 from 1 rating; 10 total users | Food-only openFDA recall Actor with monitor mode, firm enrichment and detailed input table | No n8n workflow, GitHub Action or cross-run dedupe package |
| [inexhaustible_glass/fda-intelligence-scraper](https://apify.com/inexhaustible_glass/fda-intelligence-scraper) | from `$5.00` per 1,000 results on Free; 5.00 from 1 rating; 4 total users | 8 FDA datasets covering recalls, adverse events, labels, 510k and PMA | No workflow, Action, digest or dedupe |
| [digivibetech/openfda-recall-enforcement-tracker](https://apify.com/digivibetech/openfda-recall-enforcement-tracker) | `$0.0009` per recall; 3 total users, 2 monthly users; no ratings | openFDA recall Actor with class, date, free-text and server-side monitor mode | No n8n workflow or GitHub Action |
| [datamole/fda-recalls-scraper](https://apify.com/datamole/fda-recalls-scraper) | from `$10.00` per 1,000 results on Free; 1 total user; no ratings | Recall Actor with hazard, allergen, UPC and announcement fields | No workflow package |
| [n8n template 20611](https://n8n.io/workflows/20611-detect-recalled-shopify-products-with-cpsc-fda-openai-slack-and-google-sheets/) | Free template; Shopify, OpenAI and scraping keys billed separately | Shopify catalog recall matching with CPSC, FDA, OpenAI, Slack and Sheets | Needs Shopify and OpenAI; not an openFDA recall monitor |
| [n8n template 22972](https://n8n.io/workflows/22972-monitor-eu-eudamed-recalls-and-mdr-certificates-with-apify-openai-and-slack/) | Free template; Apify and OpenAI billed separately | EU EUDAMED device recall and MDR certificate monitor | Needs an OpenAI key; EU data, not US FDA |
| [n8n template 23409](https://n8n.io/workflows/23409-monitor-french-product-recalls-with-rappelconso-gemini-google-sheets-and-gmail/) | Free template; Gemini billed separately | French RappelConso recall monitor with Gemini, Sheets and Gmail | Needs Gemini; French data, not US FDA |
| [PastLiiight/us-eu-recall-n8n-starter](https://github.com/PastLiiight/us-eu-recall-n8n-starter) | MIT code; calls a different paid Actor (`zhengheee/us-eu-product-recall-warning-unified`); $299/mo managed upsell | openFDA and EU Safety Gate CLI plus a 5-node n8n workflow | Different Actor; no local filters, dedupe, Sheets rows or GitHub Action |

## FAQ

**Is there an n8n workflow for FDA recalls?**
Yes. This repository ships an importable n8n workflow and a GitHub Action that call the FDA Recall Intelligence Apify Actor, filter recalls and deliver a digest to Slack and rows to Google Sheets. It needs no LLM, Bright Data, Decodo or openFDA key.

**Does the FDA Recall Intelligence Actor need an openFDA API key?**
No. The Actor reads the public openFDA enforcement API with no key, login or cookie. The workflow needs only your Apify API token, which Apify bills for the Actor runs.

**How do I get Slack alerts for Class I FDA recalls?**
Set `classification` to `Class I` in **Set watch settings** (or `classification: "Class I"` in the Action). The workflow sends that class to the Actor and also checks it in the Code node before building the digest.

**How do I monitor only food, drug or device recalls?**
Set `productType` to `food`, `drug` or `device`. Leave it on `all` to fetch all three product types and rank them together.

**How does the workflow avoid duplicate recall alerts?**
Each row gets a `recall_key` from the recall number, with an `event_id:product_type:date:product` fallback. The n8n Code node keeps seen keys in workflow static data for 30 days. The GitHub Action and CLI keep seen keys in `state_path` and prune entries older than `dedupe_days`.

**What does each recall row include?**
Each row carries 29 flat fields: product type, product description, classification, status, recalling firm and location, reason, recall number, initiation and report dates, termination date, distribution, quantity, event ID, voluntary or mandated, firm notification, code info, classification date, brand, generic and manufacturer names, intelligence score, source and recall key. The example file `examples/real-run.json` has five real Class I food recall rows.

**How much does a run cost?**
On 17 December 2026 the Free plan price was `$0.00005` per run start and `$0.05` per saved recall (`$50` per 1,000), with lower plan tiers at `$0.045` (Bronze), `$0.0425` (Silver) and `$0.04` (Gold). The Store page listed from `$40.00` per 1,000 results. An empty run charges only the start event. Check the [Actor page](https://apify.com/benthepythondev/fda-recall-intelligence) for current pricing.

**Can I run FDA recall monitoring from GitHub Actions without n8n?**
Yes. Use `benthepythondev00/fda-recall-intelligence-n8n-workflow@v1.0.0` with your `APIFY_TOKEN` secret. The Action writes JSON and CSV files and exposes `count`, `digest`, `output_path` and `csv_path` outputs.

**What happens when no recalls are returned or every recall was already seen?**
The n8n Code node returns no items, so Slack and Google Sheets are skipped. The GitHub Action and CLI write an empty JSON array, a CSV header row and a digest saying `FDA recalls: 0 new recalls`, with exit code 0.

**How is this different from calling the Actor API or MCP directly?**
The [FDA Recall Intelligence Actor](https://apify.com/benthepythondev/fda-recall-intelligence) runs the extraction and can be called via API or [Apify MCP](https://mcp.apify.com/?tools=benthepythondev/fda-recall-intelligence). This repository packages that Actor for scheduled automation in n8n and GitHub Actions with filters, 30-day dedupe, Slack and Google Sheets delivery.

## Attribution

Powered by FDA Recall Intelligence on Apify: https://apify.com/benthepythondev/fda-recall-intelligence

FDA Recall Intelligence API and MCP: https://mcp.apify.com/?tools=benthepythondev/fda-recall-intelligence

This project is not affiliated with or endorsed by the U.S. Food and Drug Administration (FDA).
