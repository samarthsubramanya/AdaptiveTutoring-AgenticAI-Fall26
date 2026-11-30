import test from 'node:test';
import assert from 'node:assert/strict';
import { isTerminalStatus, cancelResearch } from '../src/lib/research.mjs';


test('cancelled requests remain terminal when restored from browser session', () => {
  for (const status of ['cancelled', 'completed', 'failed']) assert.equal(isTerminalStatus(status), true);
  for (const status of ['running', 'submitted', undefined]) assert.equal(isTerminalStatus(status), false);
});

test('cancellation calls the server rather than only changing browser state', async () => {
  let sent;
  const result = await cancelResearch('req/1', async (...args) => {
    sent = args;
    return { status: 'cancelled' };
  });
  assert.deepEqual(sent, ['/requests/req%2F1/cancel', undefined, undefined, 'POST']);
  assert.equal(result.status, 'cancelled');
});

test('a finished-request conflict is preserved for UI recovery', async () => {
  await assert.rejects(cancelResearch('req1', async () => {
    throw new Error('This request has already finished.');
  }), /already finished/);
  await assert.rejects(cancelResearch('', () => assert.fail('must not send')), /No research/);
});
