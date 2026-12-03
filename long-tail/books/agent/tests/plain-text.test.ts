import {afterEach, expect, test} from 'vitest';
import {callsThenAnswers} from './replies.js';
import {dataParts, finalState, send, startAgent, textsOf, type Agent} from './support.js';

let agent: Agent | undefined;
afterEach(() => agent?.close());

const PLAIN_ANSWER =
  'A Wizard of Earthsea, Ursula K. Le Guin, 1968\nThe Left Hand of Darkness, Ursula K. Le Guin, 1969';

test('a caller offering no A2UI gets plain text with the credit, and no A2UI part', async () => {
  agent = await startAgent(
    callsThenAnswers('search_books', {author: 'Ursula K. Le Guin'}, PLAIN_ANSWER),
  );
  const answer = await send(agent.url, {text: 'Find books by Ursula K. Le Guin'});

  expect(finalState(answer)).toBe('TASK_STATE_COMPLETED');
  expect(dataParts(answer)).toEqual([]);
  expect(textsOf(answer)).toEqual([
    PLAIN_ANSWER,
    'Books and covers from Open Library (https://openlibrary.org/)',
  ]);
  expect(agent.model.lastRequestText).toMatch(/plain text/);
  expect(agent.model.lastRequestText).not.toMatch(/A2UI Express/);
});
