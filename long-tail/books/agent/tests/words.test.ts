import {afterEach, expect, test} from 'vitest';
import {answers, callsThenAnswers} from './replies.js';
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

test('a search that finds nothing is answered in words', async () => {
  const words = "I couldn't find any books for that. Try other words?";
  agent = await startAgent(callsThenAnswers('search_books', {query: 'zzzxqvnotabook'}, words));
  const answer = await send(agent.url, {text: 'zzzxqvnotabook', catalogs: [SHELFMARK_CATALOG]});

  expect(agent.model.toolResponses[0].output).toMatchObject({books: [], found: 0});
  expect(finalState(answer)).toBe('TASK_STATE_COMPLETED');
  expect(a2uiOf(answer)).toEqual([]);
  expect(textsOf(answer)).toEqual([words]);
});

test('Open Library out of reach is reported by the tool and answered in words, not retried', async () => {
  const words = "Open Library couldn't be reached right now.";
  agent = await startAgent(callsThenAnswers('search_books', {author: 'Ursula K. Le Guin'}, words), {
    openLibrary: 'unreachable',
  });
  const answer = await send(agent.url, {
    text: 'Find books by Ursula K. Le Guin',
    catalogs: [SHELFMARK_CATALOG],
  });

  expect(agent.model.toolResponses[0].output).toEqual({
    error: 'Open Library could not be reached.',
  });
  expect(agent.openLibraryRequests).toHaveLength(1);
  expect(finalState(answer)).toBe('TASK_STATE_COMPLETED');
  expect(textsOf(answer)).toEqual([words]);
});

test('a question that names nothing to look for is answered in words', async () => {
  const words = 'What would you like to find: a title, an author or a subject?';
  agent = await startAgent(answers(words));
  const answer = await send(agent.url, {text: 'Hello', catalogs: [SHELFMARK_CATALOG]});

  expect(finalState(answer)).toBe('TASK_STATE_COMPLETED');
  expect(a2uiOf(answer)).toEqual([]);
  expect(textsOf(answer)).toEqual([words]);
});

test('a message with nothing in it is asked what to look for, with no model call', async () => {
  agent = await startAgent(answers('unused'));
  const answer = await send(agent.url, {text: '  ', catalogs: [SHELFMARK_CATALOG]});

  expect(textsOf(answer)).toEqual([
    'What would you like to find? A title, an author or a subject.',
  ]);
  expect(agent.model.requestCount).toBe(0);
});
