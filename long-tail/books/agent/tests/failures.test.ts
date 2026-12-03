import {afterEach, expect, test} from 'vitest';
import {callsThenAnswers, REJECTED_ANSWER} from './replies.js';
import {
  a2uiOf,
  finalState,
  send,
  SHELFMARK_CATALOG,
  startAgent,
  textsOf,
  type Agent,
} from './support.js';

let agent: Agent | undefined;
afterEach(() => agent?.close());

test('a block the parser rejects ends the task as failed, with one plain sentence', async () => {
  agent = await startAgent(
    callsThenAnswers('search_books', {author: 'Ursula K. Le Guin'}, REJECTED_ANSWER),
  );
  const answer = await send(agent.url, {
    text: 'Find books by Ursula K. Le Guin',
    catalogs: [SHELFMARK_CATALOG],
  });

  expect(finalState(answer)).toBe('TASK_STATE_FAILED');
  expect(a2uiOf(answer)).toEqual([]);
  expect(textsOf(answer)).toEqual(["Sorry, the books couldn't be shown this time."]);
  expect(agent.warnings).toEqual(["The model's A2UI was rejected, so the turn ends"]);
  expect(agent.model.requestCount).toBe(2);
});

test('a model call that fails ends the task as failed, with one plain sentence', async () => {
  agent = await startAgent([new Error('overloaded')]);
  const answer = await send(agent.url, {
    text: 'Find books by Ursula K. Le Guin',
    catalogs: [SHELFMARK_CATALOG],
  });

  expect(finalState(answer)).toBe('TASK_STATE_FAILED');
  expect(textsOf(answer)).toEqual(["Sorry, Shelfmark couldn't answer just now. Please try again."]);
  expect(agent.model.requestCount).toBe(1);
});
