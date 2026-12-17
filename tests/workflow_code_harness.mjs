import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const workflow = JSON.parse(
  fs.readFileSync(path.join(root, 'workflows', 'fda-recall-monitor.json'), 'utf8')
);
const node = workflow.nodes.find((item) => item.name === 'Filter new recalls and build digest');
assert.ok(node, 'workflow must contain the Code node');
const code = node.parameters.jsCode;

const settings = {
  productType: 'all',
  classification: '',
  keywords: '',
  firmName: '',
  lookbackDays: 30,
  maxResults: 25,
  includeIntelligenceScore: true,
  minIntelligenceScore: 0,
  dedupeDays: 30,
  slackWebhookUrl: 'https://hooks.slack.com/services/REPLACE/WITH/YOUR/WEBHOOK',
};

function runCode(input, staticData, config = settings) {
  const $input = { all: () => input.map((json) => ({ json })) };
  const $getWorkflowStaticData = (scope) => {
    assert.equal(scope, 'global');
    return staticData;
  };
  const $ = (name) => {
    assert.equal(name, 'Set watch settings');
    return { first: () => ({ json: config }) };
  };
  const fn = new Function('$input', '$getWorkflowStaticData', '$', code);
  return fn($input, $getWorkflowStaticData, $);
}

const compactDaysAgo = (days) => {
  const now = new Date();
  const day = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() - days));
  return day.toISOString().slice(0, 10).replace(/-/g, '');
};

const baseRecall = {
  product_type: 'food',
  product_description: 'Aroma Joe\'s Sausage Cheddar Biscuit, 24 count case',
  classification: 'Class I',
  status: 'Ongoing',
  recalling_firm: 'SK Food Group',
  city: 'Groveport',
  state: 'OH',
  country: 'United States',
  postal_code: '43125',
  reason_for_recall: 'Product contains biscuits recalled by the supplier due to Listeria monocytogenes.',
  recall_number: 'H-0247-2027',
  recall_initiation_date: compactDaysAgo(2),
  report_date: compactDaysAgo(1),
  termination_date: null,
  distribution_pattern: 'Nationwide in the United States',
  product_quantity: '24 count cases',
  event_id: '100349',
  voluntary_mandated: 'Voluntary: Firm initiated',
  initial_firm_notification: 'Letter',
  code_info: 'Item 7093747',
  center_classification_date: compactDaysAgo(1),
  more_code_info: null,
  brand_name: 'Aroma Joe\'s',
  generic_name: null,
  manufacturer_name: 'SK Food Group',
  intelligence_score: 95,
};
const secondRecall = {
  ...baseRecall,
  recall_number: 'D-0196-2027',
  product_type: 'drug',
  classification: 'Class II',
  status: 'Ongoing',
  recalling_firm: 'Game Changer Products, LLC',
  product_description: 'Game Changer supplement capsules',
  reason_for_recall: 'Product may contain undeclared ingredient.',
  recall_initiation_date: compactDaysAgo(4),
  intelligence_score: 80,
  event_id: '100350',
};

// First run: both recalls are new, sorted by score then date, flat fields and digest built.
const state = {};
let out = runCode([secondRecall, baseRecall], state);
assert.equal(out.length, 1);
assert.equal(out[0].json.count, 2);
assert.equal(out[0].json.subject, 'FDA recall alert: 2 new recalls');
assert.equal(out[0].json.slackWebhookUrl, settings.slackWebhookUrl);
assert.equal(out[0].json.recalls[0].recall_number, 'H-0247-2027');
assert.equal(out[0].json.recalls[0].intelligence_score, 95);
assert.equal(out[0].json.recalls[0].recall_date.length, 10);
assert.equal(out[0].json.recalls[1].recall_number, 'D-0196-2027');
assert.equal(out[0].json.recalls[1].classification, 'Class II');
assert.equal(out[0].json.recalls[0].source, 'fda-recall-intelligence');
assert.equal(out[0].json.recalls[0].termination_date, '');
assert.equal(out[0].json.recalls[0].generic_name, '');
assert.ok(out[0].json.digest.includes('1. [Class I | score 95] SK Food Group | H-0247-2027'));
assert.ok(out[0].json.digest.includes('FDA recalls: 2 new recalls'));
assert.ok(out[0].json.digest.includes('Product: Aroma Joe\'s Sausage Cheddar Biscuit'));
assert.ok(out[0].json.digest.includes('Nationwide in the United States'));
assert.ok(out[0].json.digest.includes('Powered by https://apify.com/benthepythondev/fda-recall-intelligence'));
assert.ok(state.fdaRecallsSeen['H-0247-2027'] && state.fdaRecallsSeen['D-0196-2027']);

// Second run with the same rows returns no items, so Slack and Sheets are skipped.
assert.deepEqual(runCode([baseRecall, secondRecall], state), []);

// Only the unseen recall is returned on a later run.
const thirdRecall = {
  ...baseRecall,
  recall_number: 'Z-0001-2027',
  product_type: 'device',
  classification: 'Class I',
  recall_initiation_date: compactDaysAgo(1),
  intelligence_score: 100,
};
out = runCode([baseRecall, thirdRecall], state);
assert.equal(out.length, 1);
assert.equal(out[0].json.count, 1);
assert.equal(out[0].json.recalls[0].recall_number, 'Z-0001-2027');
assert.equal(out[0].json.subject, 'FDA recall alert: 1 new recall');

// Classification, minimum score and lookback filters run in the Code node.
out = runCode([baseRecall, secondRecall], {}, { ...settings, classification: 'class i' });
assert.equal(out[0].json.count, 1);
assert.equal(out[0].json.recalls[0].recall_number, 'H-0247-2027');
out = runCode([baseRecall, secondRecall], {}, { ...settings, minIntelligenceScore: 90 });
assert.equal(out[0].json.count, 1);
assert.equal(out[0].json.recalls[0].recall_number, 'H-0247-2027');
const oldRecall = { ...baseRecall, recall_number: 'F-0609-2015', recall_initiation_date: compactDaysAgo(3000) };
assert.deepEqual(runCode([oldRecall], {}, { ...settings, lookbackDays: 7 }), []);
assert.equal(runCode([oldRecall], {}, { ...settings, lookbackDays: 3650 }).length, 1);

// The Actor's empty-result marker, malformed rows and duplicates are ignored.
assert.deepEqual(runCode([{ status: 'no_results' }], {}), []);
assert.deepEqual(runCode([], {}), []);
assert.deepEqual(runCode([{ product_description: '' }, { recall_number: '' }], {}), []);
out = runCode([baseRecall, { ...baseRecall }], {});
assert.equal(out[0].json.count, 1);

// A single JSON array item from the HTTP Request node is unwrapped.
out = runCode([[{ ...baseRecall, recall_number: 'wrapped-id' }]], {});
assert.equal(out[0].json.count, 1);

// Missing recall_number falls back to a stable key from event_id, product_type and date.
out = runCode([{ ...baseRecall, recall_number: '', event_id: 'evt-9' }], {});
assert.equal(out[0].json.recalls[0].recall_key.startsWith('evt-9:food:'), true);
assert.ok(out[0].json.digest.includes('evt-9'));

// Missing optional fields become empty values without crashing.
out = runCode([{ ...baseRecall, city: null, state: null, brand_name: null, termination_date: null }], {});
assert.equal(out[0].json.recalls[0].city, '');
assert.equal(out[0].json.recalls[0].brand_name, '');

// Seen keys older than dedupeDays are pruned and may alert again.
const oldState = {
  fdaRecallsSeen: {
    [baseRecall.recall_number]: Date.now() - 40 * 24 * 60 * 60 * 1000,
    stale: Date.now() - 40 * 24 * 60 * 60 * 1000,
  },
};
out = runCode([baseRecall], oldState);
assert.equal(out[0].json.count, 1);
assert.ok(!('stale' in oldState.fdaRecallsSeen));
assert.ok(oldState.fdaRecallsSeen[baseRecall.recall_number] > Date.now() - 60 * 1000);

console.log('workflow code harness: all checks passed');
