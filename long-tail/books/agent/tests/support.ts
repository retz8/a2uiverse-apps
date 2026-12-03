/**
 * The tests' agent and caller. The agent runs on a free port with Genkit's mock model in place
 * of Claude and Open Library answered from `open-library/`; the caller speaks A2A 1.0 over
 * JSON-RPC, as A2UIVerse's orchestrator does.
 */

import {once} from 'node:events';
import {readFileSync} from 'node:fs';
import {createServer} from 'node:http';
import type {AddressInfo} from 'node:net';
import {genkit} from 'genkit';
import {mockModel, type MockModel, type MockRespond} from 'genkit/testing';
import type {Log} from '../src/log.js';
import {OpenLibrary} from '../src/open-library.js';
import {buildApp} from '../src/server.js';

export const SHELFMARK_CATALOG =
  'https://github.com/retz8/a2uiverse-apps/blob/main/long-tail/books/books-catalog/catalogs/v1.0/catalog.json';
export const BASIC_CATALOG = 'https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json';
export const A2UI_EXTENSION = 'https://a2ui.org/a2a-extension/a2ui/v1.0';
export const A2UI_MIME_TYPE = 'application/a2ui+json';

export interface AgentOptions {
  /** How Open Library answers: from the canned files, or not at all. */
  openLibrary?: 'canned' | 'unreachable';
  /** The contact the agent names in its requests to Open Library. */
  contact?: string;
}

export interface Agent {
  url: string;
  model: MockModel;
  /** Each request the agent made to Open Library: its address and its `User-Agent`. */
  openLibraryRequests: Array<{url: string; userAgent: string | null}>;
  /** The warnings the agent logged. */
  warnings: string[];
  close(): Promise<void>;
}

/** Starts Shelfmark with `respond` as its model. */
export async function startAgent(respond: MockRespond, options: AgentOptions = {}): Promise<Agent> {
  const server = createServer();
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  const {port} = server.address() as AddressInfo;
  const url = `http://127.0.0.1:${port}/`;

  const ai = genkit({});
  const model = mockModel(ai, {
    name: 'scripted',
    info: {supports: {multiturn: true, systemRole: true, tools: true}},
    respond,
  });
  const openLibraryRequests: Agent['openLibraryRequests'] = [];
  const warnings: string[] = [];
  const log: Log = {info: () => {}, warn: message => warnings.push(message)};
  const fetchCanned: typeof fetch = async (input, init) => {
    const address = String(input);
    openLibraryRequests.push({
      url: address,
      userAgent: new Headers(init?.headers).get('User-Agent'),
    });
    if (options.openLibrary === 'unreachable') throw new TypeError('fetch failed');
    return cannedAnswer(new URL(address));
  };

  server.on(
    'request',
    buildApp({
      url,
      ai,
      model,
      openLibrary: new OpenLibrary({
        version: '0.1.0',
        contact: options.contact,
        fetch: fetchCanned,
      }),
      log,
    }),
  );
  return {
    url,
    model,
    openLibraryRequests,
    warnings,
    close: async () => {
      server.closeAllConnections();
      server.close();
      await once(server, 'close');
    },
  };
}

/** Open Library's answer to `url` from the canned files: a 404 for anything they don't hold. */
function cannedAnswer(url: URL): Response {
  const file = cannedFile(url);
  if (!file) return new Response('Not found', {status: 404});
  const body = readFileSync(new URL(`./open-library/${file}`, import.meta.url), 'utf8');
  return new Response(body, {headers: {'Content-Type': 'application/json'}});
}

function cannedFile(url: URL): string | undefined {
  if (url.pathname === '/works/OL59800W.json') return 'work-OL59800W.json';
  if (url.pathname !== '/search.json') return undefined;
  if (url.searchParams.get('q') === 'key:/works/OL59800W') return 'search-key-OL59800W.json';
  if (url.searchParams.get('author') === 'Ursula K. Le Guin') return 'search-le-guin.json';
  return 'search-none.json';
}

/** A value read off the wire, by the shape A2A 1.0's JSON gives it. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any -- the tests read the wire's JSON loosely
export type Wire = Record<string, any>;

export interface Request {
  /** The message's text, when it has one. */
  text?: string;
  /** Renderer messages, each sent in a data part of its own marked as A2UI. */
  a2ui?: unknown[];
  /** The catalogs the caller offers for A2UI v1.0; none means it offers no A2UI. */
  catalogs?: string[];
  /** Whether the caller names the A2UI extension in its `A2A-Extensions` header. */
  extension?: boolean;
  contextId?: string;
}

export interface Answer {
  /** The `result` of each event the stream carried, in order. */
  events: Array<Wire>;
}

/** Sends one message to the agent as A2A 1.0's `SendStreamingMessage`, and reads the stream. */
export async function send(url: string, request: Request): Promise<Answer> {
  const parts: unknown[] = [];
  if (request.text !== undefined) parts.push({text: request.text});
  for (const message of request.a2ui ?? []) {
    parts.push({data: message, mediaType: A2UI_MIME_TYPE, metadata: {mimeType: A2UI_MIME_TYPE}});
  }
  const metadata = request.catalogs
    ? {a2uiRendererCapabilities: {'1.0': {supportedCatalogIds: request.catalogs}}}
    : undefined;
  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'A2A-Version': '1.0',
      ...(request.extension ? {'A2A-Extensions': A2UI_EXTENSION} : {}),
    },
    body: JSON.stringify({
      jsonrpc: '2.0',
      id: 1,
      method: 'SendStreamingMessage',
      params: {
        message: {
          messageId: crypto.randomUUID(),
          role: 'ROLE_USER',
          parts,
          ...(request.contextId ? {contextId: request.contextId} : {}),
          ...(metadata ? {metadata} : {}),
        },
      },
    }),
  });
  const events: Answer['events'] = [];
  for (const block of (await response.text()).split('\n\n')) {
    const data = block.trim().replace(/^data: /, '');
    if (!data) continue;
    const event = JSON.parse(data) as {result?: Wire; error?: unknown};
    if (event.error) throw new Error(`The agent answered an error: ${JSON.stringify(event.error)}`);
    events.push(event.result!);
  }
  return {events};
}

/** The messages of the status updates an answer carried. */
function statusMessages(answer: Answer): Array<Wire> {
  return answer.events.flatMap(event => {
    const message = event.statusUpdate?.status?.message;
    return message ? [message] : [];
  });
}

/** Every data part the answer carried. */
export function dataParts(answer: Answer): Array<Wire> {
  return statusMessages(answer).flatMap(message =>
    (message.parts as Array<Wire>).filter(part => 'data' in part),
  );
}

/** The A2UI messages the answer carried, in order. */
export function a2uiOf(answer: Answer): Array<Wire> {
  return dataParts(answer).map(part => part.data);
}

/** The texts the answer carried, in order, the last update's among them. */
export function textsOf(answer: Answer): string[] {
  return statusMessages(answer).flatMap(message =>
    (message.parts as Array<Wire>).flatMap(part =>
      typeof part.text === 'string' ? [part.text] : [],
    ),
  );
}

/** The state the task ended in. */
export function finalState(answer: Answer): string {
  return answer.events.at(-1)?.statusUpdate?.status?.state;
}

/** The context the answer's task belongs to. */
export function contextOf(answer: Answer): string {
  return answer.events[0].task.contextId;
}
