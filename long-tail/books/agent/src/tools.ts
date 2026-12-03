/**
 * Shelfmark's two tools, for data alone: one searches Open Library, one fetches a book. A tool
 * that cannot reach Open Library says so in its result, and the model says so in words.
 */

import {z, type Genkit, type ToolAction} from 'genkit';
import {OpenLibraryUnreachable, type OpenLibrary} from './open-library.js';

export const SEARCH_BOOKS = 'search_books';
export const GET_BOOK = 'get_book';

/** What a tool returns when Open Library cannot be reached or refuses. */
export const UNREACHABLE = {error: 'Open Library could not be reached.'} as const;

/** What `get_book` returns for an id Open Library has no book for. */
export const NO_SUCH_BOOK = {error: 'Open Library has no book with that id.'} as const;

const SearchInput = z.object({
  query: z.string().optional().describe("Words to look for anywhere in a book's record."),
  title: z.string().optional().describe('Words from the title.'),
  author: z.string().optional().describe("The author's name."),
  subject: z.string().optional().describe('A subject, such as "history of mathematics".'),
});

const BookInput = z.object({
  id: z.string().describe("The book's id, as search_books gives it, such as OL59800W."),
});

export function defineTools(ai: Genkit, openLibrary: OpenLibrary): ToolAction[] {
  const searchBooks = ai.defineTool(
    {
      name: SEARCH_BOOKS,
      description:
        'Searches Open Library for books by title, author, subject or any words, and returns ' +
        'the first 8 books it finds, each with its id, title, authors, first year of publication ' +
        'and cover, how many it found in all, and the credit to show with them.',
      inputSchema: SearchInput,
    },
    async input => reachOpenLibrary(() => openLibrary.search(input)),
  );
  const getBook = ai.defineTool(
    {
      name: GET_BOOK,
      description:
        'Fetches one book from Open Library by its id: its title, authors, first year, a large ' +
        'cover, its description and subjects where Open Library holds them, its page on Open ' +
        'Library, and the credit to show with it.',
      inputSchema: BookInput,
    },
    async ({id}) => reachOpenLibrary(async () => (await openLibrary.book(id)) ?? NO_SUCH_BOOK),
  );
  return [searchBooks, getBook];
}

async function reachOpenLibrary<T>(call: () => Promise<T>): Promise<T | typeof UNREACHABLE> {
  try {
    return await call();
  } catch (error) {
    if (error instanceof OpenLibraryUnreachable) return UNREACHABLE;
    throw error;
  }
}
