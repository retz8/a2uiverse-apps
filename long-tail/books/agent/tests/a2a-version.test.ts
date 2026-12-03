import {afterEach, expect, test} from 'vitest';
import {answers} from './replies.js';
import {startAgent, type Agent} from './support.js';

let agent: Agent | undefined;
afterEach(() => agent?.close());

test('a request on A2A 0.3 is refused', async () => {
  agent = await startAgent(answers('unused'));
  const response = await fetch(agent.url, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      jsonrpc: '2.0',
      id: 1,
      method: 'message/stream',
      params: {
        message: {
          kind: 'message',
          messageId: 'm1',
          role: 'user',
          parts: [{kind: 'text', text: 'Find books by Ursula K. Le Guin'}],
        },
      },
    }),
  });

  const answer = (await response.json()) as {error: {code: number; data: Array<{reason: string}>}};
  expect(answer.error.code).toBe(-32009);
  expect(answer.error.data[0].reason).toBe('VERSION_NOT_SUPPORTED');
  expect(agent.model.requestCount).toBe(0);
});
