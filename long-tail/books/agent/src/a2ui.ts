/**
 * A2UI on A2A, which upstream has no TypeScript helper for: the extension, the parts Shelfmark
 * sends, the renderer messages it reads, and the catalog it chooses for a caller.
 */

import {readRendererCapabilities, type AgentToRendererMessage} from '@a2ui/agent';
import type {Message, Part} from '@a2a-js/sdk';

/** The A2UI v1.0 extension's URI, which the card declares and a caller may name. */
export const A2UI_EXTENSION_URI = 'https://a2ui.org/a2a-extension/a2ui/v1.0';

/** The MIME type that marks a part holding A2UI. */
export const A2UI_MIME_TYPE = 'application/a2ui+json';

/** The keys a message from a renderer is told by. */
const RENDERER_MESSAGE_KEYS = ['action', 'error', 'callAgentFunction', 'rendererFunctionResponse'];

/** A text part. */
export function textPart(text: string): Part {
  return {
    content: {$case: 'text', value: text},
    metadata: undefined,
    filename: '',
    mediaType: 'text/plain',
  };
}

/** One A2UI message as a data part, marked in its metadata and its media type. */
export function a2uiPart(message: AgentToRendererMessage): Part {
  return {
    content: {$case: 'data', value: message},
    metadata: {mimeType: A2UI_MIME_TYPE},
    filename: '',
    mediaType: A2UI_MIME_TYPE,
  };
}

/**
 * The renderer messages a caller's message carries: each data part holding one, or a list of
 * them, told by what it holds whatever its mark.
 */
export function rendererMessagesOf(message: Message): Record<string, unknown>[] {
  const found: Record<string, unknown>[] = [];
  for (const part of message.parts) {
    if (part.content?.$case !== 'data') continue;
    const value: unknown = part.content.value;
    for (const candidate of Array.isArray(value) ? value : [value]) {
      if (isRendererMessage(candidate)) found.push(candidate);
    }
  }
  return found;
}

/** The text of a caller's message: its text parts, joined. */
export function textOf(message: Message): string {
  return message.parts
    .flatMap(part => (part.content?.$case === 'text' ? [part.content.value] : []))
    .join('\n')
    .trim();
}

/**
 * The catalog Shelfmark paints in for a caller: the first of `preferred` its message's
 * `a2uiRendererCapabilities` offers for A2UI v1.0, or undefined when it offers none of them.
 */
export function chooseCatalog(metadata: unknown, preferred: string[]): string | undefined {
  const offered = readRendererCapabilities(metadata, '1.0')?.['1.0']?.supportedCatalogIds ?? [];
  return preferred.find(id => offered.includes(id));
}

function isRendererMessage(value: unknown): value is Record<string, unknown> {
  return (
    isRecord(value) &&
    typeof value.version === 'string' &&
    RENDERER_MESSAGE_KEYS.some(key => key in value)
  );
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}
