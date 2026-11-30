import test from 'node:test';
import assert from 'node:assert/strict';
import { filterHistory, journalSummary, outcome } from '../src/lib/journal.mjs';

const entries = [
  { id: 'a', topic: 'algebra', problem: 'Solve x + 2 = 4', answer: '2', status: 'correct', date: '2026-10-08T12:00:00' },
  { id: 'b', topic: 'geometry', problem: 'Circle area', answer: '12', status: 'incorrect', date: '2026-10-10T12:00:00' },
  { id: 'c', topic: 'algebra', problem: 'Solve quadratic', answer: 'unsure', status: 'invalid_input', date: '2026-10-28T12:00:00' },
];

test('journal combines text, subject and outcome filters', () => {
  assert.deepEqual(filterHistory(entries, { query: 'SOLVE 2', topic: 'algebra', status: 'correct' }).map(e => e.id), ['a']);
  assert.deepEqual(filterHistory(entries, { status: 'ungraded' }).map(e => e.id), ['c']);
  assert.equal(filterHistory(entries, { query: 'does not exist' }).length, 0);
});

test('date bounds are inclusive and invalid dates do not match a date filter', () => {
  assert.deepEqual(filterHistory(entries, { from: '2026-10-10', to: '2026-10-28' }).map(e => e.id), ['b', 'c']);
  assert.equal(filterHistory(entries, { from: '2026-10-29', to: '2026-10-01' }).length, 0);
  assert.equal(filterHistory([{ ...entries[0], date: 'invalid' }], { from: '2026-01-01' }).length, 0);
});

test('summary excludes ungraded checks from accuracy', () => {
  assert.deepEqual(journalSummary(entries), { total: 3, correct: 1, incorrect: 1, ungraded: 1, accuracy: .5 });
  assert.equal(journalSummary([entries[2]]).accuracy, null);
  assert.equal(outcome('invalid_input'), 'Not graded');
});

test('filtering does not mutate source entries or reorder them', () => {
  const snapshot = JSON.stringify(entries);
  assert.deepEqual(filterHistory(entries), entries);
  filterHistory(entries, { query: 'Solve' });
  assert.equal(JSON.stringify(entries), snapshot);
});


const { journalCsv, serializeJournal } = await import('../src/lib/journal.mjs');

test('CSV export quotes delimiters, quotes, line breaks and unicode', () => {
  const csv = journalCsv([{ ...entries[0], problem: 'Solve "x", then\ncheck π', answer: '2' }]);
  assert.ok(csv.includes('"Solve ""x"", then\ncheck π"'));
  assert.ok(csv.endsWith('\r\n'));
  assert.ok(csv.startsWith('"date","topic","problem","answer","status"'));
});

test('CSV neutralizes formula-like user answers including leading whitespace', () => {
  for (const answer of ['=HYPERLINK("bad")', '+SUM(1,2)', '-1+2', '@SUM(1)', '  =1', '\t=1']) {
    assert.ok(journalCsv([{ ...entries[0], answer }]).includes('"\'' + answer.replaceAll('"', '""') + '"'));
  }
});

test('filtered exports contain only selected records and JSON retains original values', () => {
  const selected = filterHistory(entries, { topic: 'geometry' });
  const exported = serializeJournal(selected, 'json');
  assert.deepEqual(JSON.parse(exported.content), [entries[1]]);
  assert.equal(exported.filename, 'kernel-practice.json');
  assert.equal(serializeJournal(selected, 'csv').filename, 'kernel-practice.csv');
  assert.throws(() => serializeJournal(entries, 'html'), /JSON or CSV/);
});

test('empty exports still have a CSV header or a valid empty JSON array', () => {
  assert.equal(journalCsv([]).trim().split('\n').length, 1);
  assert.deepEqual(JSON.parse(serializeJournal([], 'json').content), []);
});
