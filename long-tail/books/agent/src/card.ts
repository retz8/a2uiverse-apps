/** Shelfmark's agent card: one skill, A2UI v1.0 in its own catalog and the basic one, A2A 1.0 over JSON-RPC. */

import {A2A_PROTOCOL_VERSION, type AgentCard} from '@a2a-js/sdk';
import {A2UI_EXTENSION_URI, A2UI_MIME_TYPE} from './a2ui.js';

/** The card's version: move it to one the app has never published whenever the card changes. */
export const VERSION = '0.1.0';

export const EXAMPLES = [
  'Find books by Ursula K. Le Guin',
  'What are some good books about the history of mathematics?',
  'Show me The Left Hand of Darkness',
];

/**
 * The card, served at `url`. `catalogIds` are the catalogs it paints in, in the order it
 * prefers them: Shelfmark's own, then the public basic catalog.
 */
export function agentCard(url: string, catalogIds: string[]): AgentCard {
  return {
    name: 'Shelfmark',
    description: 'Books by title, author or subject, from Open Library.',
    supportedInterfaces: [
      {url, protocolBinding: 'JSONRPC', protocolVersion: A2A_PROTOCOL_VERSION, tenant: ''},
    ],
    provider: undefined,
    version: VERSION,
    capabilities: {
      streaming: true,
      pushNotifications: false,
      extendedAgentCard: false,
      extensions: [
        {
          uri: A2UI_EXTENSION_URI,
          description: 'Provides agent driven UI using the A2UI JSON format.',
          required: false,
          params: {supportedCatalogIds: catalogIds},
        },
      ],
    },
    securitySchemes: {},
    securityRequirements: [],
    defaultInputModes: ['text/plain', A2UI_MIME_TYPE],
    defaultOutputModes: ['text/plain', A2UI_MIME_TYPE],
    skills: [
      {
        id: 'find_books',
        name: 'Find books',
        description:
          'Books by title, author or subject, with their covers, and the details of any book you pick.',
        tags: ['books', 'reading'],
        examples: EXAMPLES,
        inputModes: [],
        outputModes: [],
        securityRequirements: [],
      },
    ],
    signatures: [],
  };
}
