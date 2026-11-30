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
