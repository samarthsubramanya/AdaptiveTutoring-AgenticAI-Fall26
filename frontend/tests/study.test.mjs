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
