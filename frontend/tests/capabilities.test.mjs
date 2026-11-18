import test from 'node:test';
import assert from 'node:assert/strict';
import { capabilityQuery, libraryRange, methodHealthLabel } from '../src/lib/capabilities.mjs';

test('library queries encode every supplied filter without changing it', () => {
  const input = {query:'  checks & names  ',role:'worker',domain:'math',status:'warning',offset:12,limit:12};
  const query = new URLSearchParams(capabilityQuery(input));
  assert.equal(query.get('q'), 'checks & names');
  assert.equal(query.get('role'), 'worker');
  assert.equal(query.get('domain'), 'math');
  assert.equal(query.get('status'), 'warning');
  assert.equal(query.get('offset'), '12');
  assert.equal(input.query, '  checks & names  ');
});

test('empty filters are omitted and sensible page defaults remain', () => {
  const query = new URLSearchParams(capabilityQuery());
  assert.deepEqual([...query.keys()], ['offset','limit']);
  assert.equal(query.get('limit'), '12');
});

test('invalid filter and pagination values cannot generate requests', () => {
  for (const value of [{query:null},{query:'x'.repeat(201)},{role:'root'}, {status:'invalid'},
    {offset:-1},{offset:1.5},{limit:0},{limit:101},{domain:3}]) {
    assert.throws(() => capabilityQuery(value));
  }
});

test('page ranges represent empty, complete and partial pages', () => {
  assert.deepEqual(libraryRange(0,0,12), {first:0,last:0,previous:false,next:false});
  assert.deepEqual(libraryRange(25,12,12), {first:13,last:24,previous:true,next:true});
  assert.deepEqual(libraryRange(25,24,12), {first:25,last:25,previous:true,next:false});
  assert.deepEqual(libraryRange(2,12,12), {first:0,last:0,previous:true,next:false});
});

test('invalid server totals do not produce broken range labels', () => {
  for (const value of [NaN, Infinity, -1, '12']) {
    assert.deepEqual(libraryRange(value,0,12), {first:0,last:0,previous:false,next:false});
  }
});

test('health labels describe file checks without claiming execution authority', () => {
  assert.equal(methodHealthLabel('ok'), 'Checks passed');
  assert.equal(methodHealthLabel('warning'), 'Review');
  assert.equal(methodHealthLabel('error'), 'Needs attention');
  assert.equal(methodHealthLabel('unexpected'), 'Not checked');
});
