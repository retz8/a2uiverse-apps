import {afterEach, expect, test} from 'vitest';
import {callsThenAnswers, LIST_ANSWER, LIST_WITHOUT_CREDIT} from './replies.js';
import {
  A2UI_MIME_TYPE,
  a2uiOf,
  BASIC_CATALOG,
  dataParts,
  finalState,
  send,
  SHELFMARK_CATALOG,
  startAgent,
  textsOf,
  type Agent,
} from './support.js';

const QUESTION = 'Find books by Ursula K. Le Guin';
const SEARCH = {author: 'Ursula K. Le Guin'};

let agent: Agent | undefined;
afterEach(() => agent?.close());

test("a question is answered in Shelfmark's catalog whenever the caller offers it", async () => {
  agent = await startAgent(callsThenAnswers('search_books', SEARCH, LIST_ANSWER));
  const answer = await send(agent.url, {
    text: QUESTION,
    catalogs: [BASIC_CATALOG, SHELFMARK_CATALOG],
    extension: true,
  });

  expect(finalState(answer)).toBe('TASK_STATE_COMPLETED');
  const [create] = a2uiOf(answer);
  expect(create.version).toBe('1.0');
  expect(create.createSurface.surfaceId).toBe('books_le_guin');
  expect(create.createSurface.catalogId).toBe(SHELFMARK_CATALOG);
  for (const part of dataParts(answer)) {
    expect(part.mediaType).toBe(A2UI_MIME_TYPE);
    expect(part.metadata).toEqual({mimeType: A2UI_MIME_TYPE});
  }
  expect(textsOf(answer)).toEqual([]);
  expect(agent.warnings).toEqual([]);
});

test('the model is shown the books Open Library found, each with its cover, and the credit', async () => {
  agent = await startAgent(callsThenAnswers('search_books', SEARCH, LIST_ANSWER));
  await send(agent.url, {text: QUESTION, catalogs: [SHELFMARK_CATALOG]});

  const [search] = agent.model.toolResponses;
  const result = search.output as {books: Array<Record<string, unknown>>; found: number};
  expect(search.name).toBe('search_books');
  expect(result.found).toBe(280);
  expect(result.books).toHaveLength(8);
  expect(result.books[1]).toEqual({
    id: 'OL59800W',
    title: 'The Left Hand of Darkness',
    authors: ['Ursula K. Le Guin'],
    firstPublished: 1969,
    cover: 'https://covers.openlibrary.org/b/id/10618463-M.jpg',
  });
  expect(result).toMatchObject({
    credit: {text: 'Books and covers from Open Library', url: 'https://openlibrary.org/'},
  });
  expect(agent.model.lastRequestText).toMatch(/You are Shelfmark/);
  expect(agent.model.lastRequestText).toMatch(/A2UI Express/);
});

test('Open Library is asked in the agent name, and with the contact when one is set', async () => {
  agent = await startAgent(callsThenAnswers('search_books', SEARCH, LIST_ANSWER));
  await send(agent.url, {text: QUESTION, catalogs: [SHELFMARK_CATALOG]});
  expect(agent.openLibraryRequests.map(request => request.userAgent)).toEqual(['Shelfmark/0.1.0']);
  await agent.close();

  agent = await startAgent(callsThenAnswers('search_books', SEARCH, LIST_ANSWER), {
    contact: 'reader@example.com',
  });
  await send(agent.url, {text: QUESTION, catalogs: [SHELFMARK_CATALOG]});
  expect(agent.openLibraryRequests[0].userAgent).toBe('Shelfmark/0.1.0 (reader@example.com)');
});

test('a caller offering the public basic catalog alone is answered in it', async () => {
  agent = await startAgent(callsThenAnswers('search_books', SEARCH, LIST_ANSWER));
  const answer = await send(agent.url, {text: QUESTION, catalogs: [BASIC_CATALOG]});

  expect(finalState(answer)).toBe('TASK_STATE_COMPLETED');
  expect(a2uiOf(answer)[0].createSurface.catalogId).toBe(BASIC_CATALOG);
});

test('a surface sent without the credit is written to the log', async () => {
  agent = await startAgent(callsThenAnswers('search_books', SEARCH, LIST_WITHOUT_CREDIT));
  const answer = await send(agent.url, {text: QUESTION, catalogs: [SHELFMARK_CATALOG]});

  expect(finalState(answer)).toBe('TASK_STATE_COMPLETED');
  expect(agent.warnings).toEqual([
    'Surface books_le_guin was sent without the Open Library credit, which its books need',
  ]);
});
