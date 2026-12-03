/**
 * Open Library, as Shelfmark reads it: its search, a book by its id, and its covers by cover id.
 * No key is needed. Open Library asks each client to name itself and give an email address to
 * reach it by, so every request carries the agent's name and, when it is set, the contact.
 */

/** The credit every surface that shows books carries: Open Library's name and its address. */
export const CREDIT = {
  text: 'Books and covers from Open Library',
  url: 'https://openlibrary.org/',
} as const;

export type Credit = typeof CREDIT;

/** A book in a list of search results. */
export interface BookSummary {
  /** The book's Open Library work id, such as `OL59800W`. */
  id: string;
  title: string;
  authors: string[];
  firstPublished: number | null;
  /** A medium cover, or Open Library's own picture for a book with none. */
  cover: string;
}

export interface SearchResult {
  books: BookSummary[];
  /** How many books Open Library found in all, of which `books` holds the first. */
  found: number;
  credit: Credit;
}

/** One book, opened. */
export interface Book {
  id: string;
  title: string;
  authors: string[];
  firstPublished: number | null;
  /** A large cover, or Open Library's own picture for a book with none. */
  cover: string;
  /** The book's description as plain text, shortened, or null when Open Library has none. */
  description: string | null;
  subjects: string[];
  /** The book's page on Open Library. */
  link: string;
  credit: Credit;
}

/** What a search asks for. At least one field names something to look for. */
export interface SearchQuery {
  query?: string;
  title?: string;
  author?: string;
  subject?: string;
}

/** Open Library could not be reached, or refused the request. */
export class OpenLibraryUnreachable extends Error {
  constructor(reason: string, options?: {cause?: unknown}) {
    super(`Open Library could not be reached: ${reason}`, options);
    this.name = 'OpenLibraryUnreachable';
  }
}

export interface OpenLibraryOptions {
  /** The agent's version, named in every request beside its name. */
  version: string;
  /** The email address of whoever runs the agent. Requests name the agent alone without it. */
  contact?: string;
  /** The fetch to make requests with; the tests hand it canned answers. */
  fetch?: typeof fetch;
}

const SITE = 'https://openlibrary.org';
const COVERS = 'https://covers.openlibrary.org/b/id';
/** The picture Open Library itself shows for a book with no cover. */
const NO_COVER = `${SITE}/images/icons/avatar_book.png`;
const SEARCH_FIELDS = 'key,title,author_name,first_publish_year,cover_i';
const LIST_LENGTH = 8;
const TIMEOUT_MS = 10_000;
const DESCRIPTION_LENGTH = 1200;
const SUBJECT_COUNT = 10;
const WORK_ID = /^OL\d+W$/;

interface SearchDoc {
  key?: string;
  title?: string;
  author_name?: string[];
  first_publish_year?: number;
  cover_i?: number;
}

interface SearchAnswer {
  numFound?: number;
  docs?: SearchDoc[];
}

interface WorkAnswer {
  title?: string;
  description?: string | {value?: string};
  subjects?: string[];
  covers?: number[];
}

export class OpenLibrary {
  private readonly userAgent: string;
  private readonly fetch: typeof fetch;

  constructor(options: OpenLibraryOptions) {
    const name = `Shelfmark/${options.version}`;
    this.userAgent = options.contact ? `${name} (${options.contact})` : name;
    this.fetch = options.fetch ?? globalThis.fetch;
  }

  /** The first books a search finds, in Open Library's order. */
  async search(query: SearchQuery): Promise<SearchResult> {
    const params = new URLSearchParams();
    const fields: Array<[keyof SearchQuery, string]> = [
      ['query', 'q'],
      ['title', 'title'],
      ['author', 'author'],
      ['subject', 'subject'],
    ];
    for (const [field, param] of fields) {
      const value = query[field]?.trim();
      if (value) params.set(param, value);
    }
    if (params.size === 0) return {books: [], found: 0, credit: CREDIT};
    params.set('fields', SEARCH_FIELDS);
    params.set('limit', String(LIST_LENGTH));

    const answer = (await this.get(`${SITE}/search.json?${params}`)) as SearchAnswer;
    const books = (answer.docs ?? []).flatMap(doc => {
      const summary = toSummary(doc);
      return summary ? [summary] : [];
    });
    return {books, found: answer.numFound ?? books.length, credit: CREDIT};
  }

  /** One book by its Open Library work id, or null when Open Library has no such book. */
  async book(id: string): Promise<Book | null> {
    const workId = toWorkId(id);
    if (!workId) return null;
    const work = (await this.get(`${SITE}/works/${workId}.json`, {
      missing: null,
    })) as WorkAnswer | null;
    if (!work) return null;
    const params = new URLSearchParams({q: `key:/works/${workId}`, fields: SEARCH_FIELDS});
    const answer = (await this.get(`${SITE}/search.json?${params}`)) as SearchAnswer;
    const doc = answer.docs?.[0];
    const coverId = doc?.cover_i ?? work.covers?.find(cover => cover > 0);
    return {
      id: workId,
      title: work.title ?? doc?.title ?? '',
      authors: uniqueNames(doc?.author_name),
      firstPublished: doc?.first_publish_year ?? null,
      cover: coverUrl(coverId, 'L'),
      description: toDescription(work.description),
      subjects: toSubjects(work.subjects),
      link: `${SITE}/works/${workId}`,
      credit: CREDIT,
    };
  }

  /**
   * The JSON Open Library answers a GET with. A 404 answers `missing` when one is given;
   * anything else that is not a success, and no answer in time, is `OpenLibraryUnreachable`.
   */
  private async get(url: string, options?: {missing: null}): Promise<unknown> {
    let response: Response;
    try {
      response = await this.fetch(url, {
        headers: {'User-Agent': this.userAgent, Accept: 'application/json'},
        signal: AbortSignal.timeout(TIMEOUT_MS),
      });
    } catch (error) {
      throw new OpenLibraryUnreachable('no answer', {cause: error});
    }
    if (response.status === 404 && options) return options.missing;
    if (!response.ok) throw new OpenLibraryUnreachable(`HTTP ${response.status}`);
    try {
      return await response.json();
    } catch (error) {
      throw new OpenLibraryUnreachable('an answer that is not JSON', {cause: error});
    }
  }
}

function toSummary(doc: SearchDoc): BookSummary | null {
  const id = doc.key ? toWorkId(doc.key) : null;
  if (!id || !doc.title) return null;
  return {
    id,
    title: doc.title,
    authors: uniqueNames(doc.author_name),
    firstPublished: doc.first_publish_year ?? null,
    cover: coverUrl(doc.cover_i, 'M'),
  };
}

/** Authors as Open Library lists them, a name listed twice kept once. */
function uniqueNames(names: string[] | undefined): string[] {
  return [...new Set(names ?? [])];
}

/** A work id from what names one: `OL59800W`, `/works/OL59800W` or its address. */
function toWorkId(value: string): string | null {
  const last = value.trim().replace(/\/+$/, '').split('/').pop() ?? '';
  const id = last.toUpperCase();
  return WORK_ID.test(id) ? id : null;
}

function coverUrl(coverId: number | undefined, size: 'M' | 'L'): string {
  return coverId && coverId > 0 ? `${COVERS}/${coverId}-${size}.jpg` : NO_COVER;
}

/** A description as plain text: links turned to their words, shortened at a word. */
function toDescription(description: WorkAnswer['description']): string | null {
  const raw = typeof description === 'string' ? description : description?.value;
  if (!raw) return null;
  const text = raw
    .replace(/\r\n?/g, '\n')
    .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/^>\s?/gm, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
  if (!text) return null;
  if (text.length <= DESCRIPTION_LENGTH) return text;
  const cut = text.slice(0, DESCRIPTION_LENGTH);
  return `${cut.slice(0, cut.lastIndexOf(' ')).trimEnd()}…`;
}

/** The book's subjects people read, without Open Library's machine tags such as `award:…`. */
function toSubjects(subjects: string[] | undefined): string[] {
  const seen = new Set<string>();
  const kept: string[] = [];
  for (const subject of subjects ?? []) {
    const name = subject.trim();
    const key = name.toLowerCase();
    if (!name || name.includes(':') || seen.has(key)) continue;
    seen.add(key);
    kept.push(name);
    if (kept.length === SUBJECT_COUNT) break;
  }
  return kept;
}
