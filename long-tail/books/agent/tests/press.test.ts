import {afterEach, expect, test} from 'vitest';
import type {MockRespondFn} from 'genkit/testing';
import {BOOK_ANSWER, callsThenAnswers, LIST_ANSWER} from './replies.js';
import {
  a2uiOf,
  contextOf,
  finalState,
  send,
  SHELFMARK_CATALOG,
  startAgent,
  type Agent,
} from './support.js';

let agent: Agent | undefined;
afterEach(() => agent?.close());

/** The action a press on The Left Hand of Darkness sends. */
const PRESS = {
  version: '1.0',
  action: {
    name: 'open_book',
    surfaceId: 'books_le_guin',
    sourceComponentId: 'book',
    timestamp: '2026-12-03T09:00:00.000Z',
    context: {id: 'OL59800W'},
  },
};

/** A model that opens the book an open_book action names. */
const opensTheBook: MockRespondFn = (request, context) => {
  const last = request.messages.at(-1);
  const text = last?.content.map(part => part.text ?? '').join('') ?? '';
  if (last?.role === 'user' && text.includes('open_book')) {
    const {action} = JSON.parse(text) as typeof PRESS;
    return {toolRequests: [{name: 'get_book', input: {id: action.context.id}}]};
  }
  return callsThenAnswers(
    'search_books',
    {author: 'Ursula K. Le Guin'},
    BOOK_ANSWER,
  )(request, context);
};

test('a press reaches the model as its action, and the book it opens is painted', async () => {
  agent = await startAgent(opensTheBook);
  const answer = await send(agent.url, {a2ui: [PRESS], catalogs: [SHELFMARK_CATALOG]});

  expect(finalState(answer)).toBe('TASK_STATE_COMPLETED');
  const turn = agent.model.requests[0].messages.at(-1)!;
  expect(JSON.parse(turn.content[0].text!)).toEqual(PRESS);

  const [book] = agent.model.toolResponses;
  expect(book.name).toBe('get_book');
  expect(book.output).toMatchObject({
    id: 'OL59800W',
    title: 'The Left Hand of Darkness',
    authors: ['Ursula K. Le Guin'],
    firstPublished: 1969,
    cover: 'https://covers.openlibrary.org/b/id/10618463-L.jpg',
    link: 'https://openlibrary.org/works/OL59800W',
  });
  const {description, subjects} = book.output as {description: string; subjects: string[]};
  expect(description).toMatch(/^Comment by Kim Stanley Robinson, on The Guardian's website:/);
  expect(subjects).toContain('Science fiction');
  expect(subjects.some(subject => subject.includes(':'))).toBe(false);

  const [create] = a2uiOf(answer);
  expect(create.createSurface).toMatchObject({
    surfaceId: 'book_ol59800w',
    catalogId: SHELFMARK_CATALOG,
  });
});

test("a press after a question is the next turn of that context's conversation", async () => {
  let turns = 0;
  agent = await startAgent((request, context) => {
    turns += 1;
    const respond = turns <= 2 ? callsThenAnswers('search_books', {}, LIST_ANSWER) : opensTheBook;
    return respond(request, context);
  });
  const question = await send(agent.url, {
    text: 'Find books by Ursula K. Le Guin',
    catalogs: [SHELFMARK_CATALOG],
  });
  await send(agent.url, {
    a2ui: [PRESS],
    catalogs: [SHELFMARK_CATALOG],
    contextId: contextOf(question),
  });

  const pressed = agent.model.requests[2].messages;
  expect(pressed.map(message => message.role)).toEqual([
    'system',
    'user',
    'model',
    'tool',
    'model',
    'user',
  ]);
  expect(pressed[1].content[0].text).toBe('Find books by Ursula K. Le Guin');
});
