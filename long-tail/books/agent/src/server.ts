/** Shelfmark's A2A server: its card and A2A 1.0 over JSON-RPC, on one address. */

import {AGENT_CARD_PATH} from '@a2a-js/sdk';
import {DefaultRequestHandler, InMemoryTaskStore} from '@a2a-js/sdk/server';
import {agentCardHandler, jsonRpcHandler, UserBuilder} from '@a2a-js/sdk/server/express';
import express, {type Express} from 'express';
import type {Genkit, ModelArgument} from 'genkit';
import {agentCard} from './card.js';
import {loadCatalogs} from './catalogs.js';
import {ShelfmarkExecutor} from './executor.js';
import {consoleLog, type Log} from './log.js';
import type {OpenLibrary} from './open-library.js';
import {defineTools} from './tools.js';

export interface AppOptions {
  /** The address the card says the agent answers at. */
  url: string;
  /** The Genkit instance the model and the tools run in. */
  ai: Genkit;
  model: ModelArgument;
  openLibrary: OpenLibrary;
  log?: Log;
}

/** The app serving the card at `/.well-known/agent-card.json` and JSON-RPC at `/`. */
export function buildApp(options: AppOptions): Express {
  const catalogs = loadCatalogs();
  const card = agentCard(options.url, [catalogs.own.catalog.id, catalogs.basic.catalog.id]);
  const executor = new ShelfmarkExecutor({
    ai: options.ai,
    model: options.model,
    tools: defineTools(options.ai, options.openLibrary),
    catalogs,
    log: options.log ?? consoleLog,
  });
  const requestHandler = new DefaultRequestHandler(card, new InMemoryTaskStore(), executor);

  const app = express();
  app.use(`/${AGENT_CARD_PATH}`, agentCardHandler({agentCardProvider: requestHandler}));
  app.use(jsonRpcHandler({requestHandler, userBuilder: UserBuilder.noAuthentication}));
  return app;
}
