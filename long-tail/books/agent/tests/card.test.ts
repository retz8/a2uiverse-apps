import {afterEach, expect, test} from 'vitest';
import {answers} from './replies.js';
import {
  A2UI_EXTENSION,
  BASIC_CATALOG,
  SHELFMARK_CATALOG,
  startAgent,
  type Agent,
  type Wire,
} from './support.js';

let agent: Agent | undefined;
afterEach(() => agent?.close());

test('the card declares A2UI v1.0 in both catalogs, its own first, and one JSON-RPC interface', async () => {
  agent = await startAgent(answers('unused'));
  const response = await fetch(new URL('.well-known/agent-card.json', agent.url));
  const card = (await response.json()) as Wire;

  expect(card.name).toBe('Shelfmark');
  expect(card.version).toBe('0.1.0');
  expect(card.supportedInterfaces).toEqual([
    {url: agent.url, protocolBinding: 'JSONRPC', protocolVersion: '1.0', tenant: ''},
  ]);
  expect(card.capabilities.streaming).toBe(true);
  expect(card.capabilities.extensions).toEqual([
    expect.objectContaining({
      uri: A2UI_EXTENSION,
      params: {supportedCatalogIds: [SHELFMARK_CATALOG, BASIC_CATALOG]},
    }),
  ]);
  expect(card.securitySchemes).toEqual({});
  expect(card.skills).toHaveLength(1);
  expect(card.skills[0].name).toBe('Find books');
  expect(card.skills[0].examples).toEqual([
    'Find books by Ursula K. Le Guin',
    'What are some good books about the history of mathematics?',
    'Show me The Left Hand of Darkness',
  ]);
});
