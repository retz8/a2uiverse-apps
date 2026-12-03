/** Starts Shelfmark: `pnpm start [--host localhost] [--port 13002]`. */

import {existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';
import {anthropic} from '@genkit-ai/anthropic';
import {genkit} from 'genkit';
import {VERSION} from './card.js';
import {consoleLog} from './log.js';
import {OpenLibrary} from './open-library.js';
import {buildApp} from './server.js';

export const DEFAULT_MODEL = 'claude-sonnet-5-5';

/** The untracked `.env` beside `.env.example` in the agent's folder. */
const ENV_FILE = fileURLToPath(new URL('../.env', import.meta.url));

const NO_KEY =
  'Shelfmark needs an Anthropic API key: set ANTHROPIC_API_KEY in the environment, ' +
  'or in .env beside .env.example.';

function main(): void {
  const {values} = parseArgs({
    options: {
      host: {type: 'string', default: 'localhost'},
      port: {type: 'string', default: '13002'},
    },
  });
  const host = values.host;
  const port = Number(values.port);

  if (existsSync(ENV_FILE)) process.loadEnvFile(ENV_FILE);
  if (!process.env.ANTHROPIC_API_KEY) {
    console.error(NO_KEY);
    process.exit(1);
  }
  const modelId = process.env.SHELFMARK_MODEL || DEFAULT_MODEL;

  const ai = genkit({plugins: [anthropic()]});
  const url = `http://${host}:${port}/`;
  const app = buildApp({
    url,
    ai,
    model: anthropic.model(modelId),
    openLibrary: new OpenLibrary({version: VERSION, contact: process.env.SHELFMARK_CONTACT}),
  });
  app.listen(port, host, error => {
    if (error) throw error;
    consoleLog.info(`Shelfmark on ${url}, running ${modelId}`);
  });
}

main();
