import test from 'node:test';
import assert from 'node:assert/strict';
import { moveItem, filterCollections, readCollectionFile, studyPath } from '../src/lib/study.mjs';

test('moving selected problems preserves every ID and never mutates the source', () => {
  const source = ['a', 'b', 'c'];
  assert.deepEqual(moveItem(source, 1, -1), ['b', 'a', 'c']);
  assert.deepEqual(moveItem(source, 1, 1), ['a', 'c', 'b']);
  assert.deepEqual(moveItem(source, 0, -1), source);
  assert.deepEqual(moveItem(source, 2, 1), source);
  assert.deepEqual(moveItem(source, -1, 1), source);
  assert.deepEqual(moveItem(source, 1, 3), source);
  assert.deepEqual(source, ['a', 'b', 'c']);
});

test('collection search combines tags with all search terms', () => {
  const rows = [{title:'Algebra review',description:'Friday practice',tags:['math']}, {title:'Geometry',description:'Shapes',tags:['math']}];
  assert.deepEqual(filterCollections(rows, 'REVIEW Friday', 'math'), [rows[0]]);
  assert.equal(filterCollections(rows, 'review', 'other').length, 0);
});

test('imports accept only bounded versioned collection documents', async () => {
  const doc = {kind:'kernel.collection',format_version:1,title:'Review',item_ids:['a']};
  assert.deepEqual(await readCollectionFile(new File([JSON.stringify(doc)], 'set.json')), doc);
  await assert.rejects(readCollectionFile(new File(['not json'], 'bad.json')), /valid JSON/);
  await assert.rejects(readCollectionFile(new File(['{}'], 'bad.json')), /version 1/);
  await assert.rejects(readCollectionFile(new File(['x'.repeat(131073)], 'large.json')), /128 KB/);
});

test('learner IDs are encoded as one URL segment', () => {
  assert.equal(studyPath('a/b', '/collections'), '/study/a%2Fb/collections');
});


const {quizSeconds, clockLabel, unsavedQuizAnswers} = await import('../src/lib/study.mjs');

test('quiz countdown uses server snapshot rather than trusting the client wall clock', () => {
  const server = '2026-11-29T12:00:00Z';
  const deadline = '2026-11-29T12:15:00Z';
  assert.equal(quizSeconds(deadline, server, 1000, 61000), 840);
  assert.equal(quizSeconds(deadline, server, 1000, 1000 + 9999999), 0);
  assert.equal(quizSeconds(null, server, 1000, 9000), null);
  assert.equal(quizSeconds('invalid', server, 1000, 2000), 0);
  assert.equal(clockLabel(61), '01:01');
  assert.equal(clockLabel(null), 'Untimed');
});

test('unsaved quiz drafts distinguish blank unchanged and edited answers', () => {
  const items=[{id:'a',answer:'6'},{id:'b',answer:''},{id:'c',answer:'5'}];
  assert.deepEqual(unsavedQuizAnswers(items,{a:' 6 ',b:'3',c:''}),['b','c']);
  assert.deepEqual(unsavedQuizAnswers(items,{}),[]);
});


const {weekMonday, shiftWeek, quizzesForTask} = await import('../src/lib/study.mjs');

test('weekly planner normalizes Sunday and crosses year boundaries correctly', () => {
  assert.equal(weekMonday('2026-11-29'), '2026-11-23');
  assert.equal(weekMonday('2026-11-23'), '2026-11-23');
  assert.equal(shiftWeek('2026-12-28', 1), '2027-01-04');
  assert.equal(shiftWeek('2026-01-05', -1), '2025-12-29');
  assert.equal(weekMonday(''), '');
  assert.equal(shiftWeek('not a date', 1), '');
});

test('planner completion choices exclude active and unrelated quiz results', () => {
  const rows=[{id:'a',status:'completed',collection_id:'set1'}, {id:'b',status:'active',collection_id:'set1'}, {id:'c',status:'completed',collection_id:'set2'}];
  assert.deepEqual(quizzesForTask(rows,{collection_id:'set1'}),[rows[0]]);
});

test('quiz clocks reject invalid client timestamps and never display NaN', () => {
  const server = '2026-11-29T12:00:00Z';
  const deadline = '2026-11-29T12:15:00Z';
  for (const invalid of [NaN, Infinity, -Infinity, undefined, '1000']) {
    assert.equal(quizSeconds(deadline, server, invalid, 1000), 0);
    assert.equal(quizSeconds(deadline, server, 1000, invalid), 0);
    assert.equal(clockLabel(invalid), '00:00');
  }
});

test('weekly navigation rejects impossible calendar dates and out-of-range shifts', () => {
  for (const invalid of ['2026-02-30', '2026-02-29', '2026-04-31', '2026-2-03', '0000-01-01', null]) {
    assert.equal(weekMonday(invalid), '');
    assert.equal(shiftWeek(invalid, 1), '');
  }
  assert.equal(weekMonday('2028-02-29'), '2028-02-28');
  assert.equal(weekMonday('0001-01-01'), '0001-01-01');
  assert.equal(shiftWeek('2026-01-05', Number.MAX_SAFE_INTEGER), '');
  assert.equal(shiftWeek('9999-12-27', 1), '');
  const original = new Date(2026, 10, 29);
  const timestamp = original.getTime();
  assert.equal(weekMonday(original), '2026-11-23');
  assert.equal(shiftWeek(original, 1), '2026-12-06');
  assert.equal(original.getTime(), timestamp);
});
