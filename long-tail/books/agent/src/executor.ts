/**
 * Shelfmark's A2A executor: one turn of a conversation, streamed in status updates.
 *
 * A turn follows upstream A2UI's agent integration guide. The caller's renderer capabilities
 * decide whether the turn draws A2UI, and in which catalog. A press is read by the SDK's
 * renderer-message processor and handed to the model as the next turn of the conversation. The
 * model's text stream goes through the SDK's stream parser, and each A2UI message it makes ready
 * is sent in the message of a status update.
 */

import {randomUUID} from 'node:crypto';
import {
  A2uiError,
  A2uiGenerator,
  RendererToAgentMessageProcessor,
  type A2uiRequestProcessor,
  type AgentToRendererMessage,
  type ResponsePart,
  type ResponseStream,
} from '@a2ui/agent';
import {Role, TaskState, type Message, type Part, type Task} from '@a2a-js/sdk';
import {
  AgentEvent,
  type AgentExecutor,
  type ExecutionEventBus,
  type RequestContext,
} from '@a2a-js/sdk/server';
import type {Genkit, MessageData, ModelArgument, ToolAction} from 'genkit';
import {
  A2UI_EXTENSION_URI,
  a2uiPart,
  chooseCatalog,
  rendererMessagesOf,
  textOf,
  textPart,
} from './a2ui.js';
import type {Catalogs} from './catalogs.js';
import type {Log} from './log.js';
import {CREDIT} from './open-library.js';
import {a2uiPrompt, plainPrompt} from './prompts.js';
import {GET_BOOK, SEARCH_BOOKS} from './tools.js';

export const NO_QUESTION = 'What would you like to find? A title, an author or a subject.';
export const REJECTED = "Sorry, the books couldn't be shown this time.";
export const MODEL_FAILED = "Sorry, Shelfmark couldn't answer just now. Please try again.";
export const PLAIN_CREDIT = `${CREDIT.text} (${CREDIT.url})`;

/**
 * The model's settings: room for its thinking and a screen, at medium effort. Thinking is left
 * at the model's default, adaptive, and `temperature` is never sent, since Claude Sonnet 5.5
 * refuses any value but its default.
 */
const MODEL_CONFIG = {maxOutputTokens: 16_000, output_config: {effort: 'medium'}};

/** The A2UI messages that name a surface. */
const SURFACE_MESSAGES = ['createSurface', 'updateComponents', 'updateDataModel', 'deleteSurface'];

export interface ExecutorOptions {
  ai: Genkit;
  model: ModelArgument;
  tools: ToolAction[];
  catalogs: Catalogs;
  log: Log;
}

/** A conversation: the system prompt it started under, and its messages since. */
interface Conversation {
  prompt: string;
  messages: MessageData[];
}

/** The stream parser rejected a block. `parts` holds what it made ready before, which is sent. */
class Rejected extends Error {
  constructor(
    readonly parts: ResponsePart[],
    options: {cause: unknown},
  ) {
    super("A block of the model's A2UI was rejected", options);
  }
}

/** The model stopped for a reason other than finishing, such as declining to answer. */
class Unfinished extends Error {}

/** Answers each A2A message with one turn of the model. */
export class ShelfmarkExecutor implements AgentExecutor {
  private readonly conversations = new Map<string, Conversation>();
  private readonly running = new Map<string, AbortController>();
  private readonly generator: A2uiGenerator;
  /** The catalogs Shelfmark paints in, in the order it prefers them. */
  private readonly catalogIds: string[];
  /** The A2UI prompt for each catalog, which ends with the SDK's snippet for that catalog. */
  private readonly prompts = new Map<string, string>();
  private readonly plain = plainPrompt();

  constructor(private readonly options: ExecutorOptions) {
    const {own, basic} = options.catalogs;
    this.generator = new A2uiGenerator([own, basic]);
    this.catalogIds = [own.catalog.id, basic.catalog.id];
    for (const id of this.catalogIds) {
      this.prompts.set(id, a2uiPrompt(this.generator.createProcessor(offering(id)).promptSnippet));
    }
  }

  async execute(requestContext: RequestContext, eventBus: ExecutionEventBus): Promise<void> {
    const {taskId, contextId, userMessage} = requestContext;
    // Negotiated ahead of the first event, which a streamed answer's headers go out with.
    const processor = this.negotiate(requestContext);
    eventBus.publish(AgentEvent.task(requestContext.task ?? submitted(requestContext)));
    const reply = new Reply(eventBus, taskId, contextId);
    reply.status(TaskState.TASK_STATE_WORKING);
    const abort = new AbortController();
    this.running.set(taskId, abort);

    try {
      const {input, rendererMessages} = await this.readInput(userMessage, processor, reply);
      if (input !== undefined) {
        await this.answer(input, contextId, processor, reply, abort.signal);
      } else if (rendererMessages === 0) {
        reply.say(NO_QUESTION);
      }
      reply.end(TaskState.TASK_STATE_COMPLETED);
    } catch (error) {
      if (abort.signal.aborted) {
        reply.end(TaskState.TASK_STATE_CANCELED);
      } else if (error instanceof Rejected) {
        this.options.log.warn("The model's A2UI was rejected, so the turn ends", error.cause);
        reply.send(error.parts);
        reply.flushText();
        reply.end(TaskState.TASK_STATE_FAILED, REJECTED);
      } else {
        this.options.log.warn('The turn failed', error);
        reply.end(TaskState.TASK_STATE_FAILED, MODEL_FAILED);
      }
    } finally {
      this.running.delete(taskId);
    }
  }

  async cancelTask(taskId: string): Promise<void> {
    this.running.get(taskId)?.abort();
  }

  /**
   * The request's A2UI processor, for the catalog Shelfmark chooses from what the caller offers,
   * or undefined when it offers no A2UI v1.0 in either catalog. A caller that names the A2UI
   * extension has it activated.
   */
  private negotiate(requestContext: RequestContext): A2uiRequestProcessor | undefined {
    let catalogId: string | undefined;
    try {
      catalogId = chooseCatalog(requestContext.userMessage.metadata, this.catalogIds);
    } catch (error) {
      if (!(error instanceof A2uiError)) throw error;
      this.options.log.info(`The caller's A2UI capabilities can't be used: ${error.message}`);
      return undefined;
    }
    if (catalogId === undefined) return undefined;
    const call = requestContext.context;
    if (call.requestedExtensions?.includes(A2UI_EXTENSION_URI)) {
      call.addActivatedExtension(A2UI_EXTENSION_URI);
    }
    return this.generator.createProcessor(offering(catalogId));
  }

  /**
   * The turn's input for the model, and how many renderer messages the request held. A press
   * becomes the model's input as the JSON of its action message, as step 4 of upstream's guide
   * has it; otherwise the input is the message's text.
   */
  private async readInput(
    message: Message,
    processor: A2uiRequestProcessor | undefined,
    reply: Reply,
  ): Promise<{input: string | undefined; rendererMessages: number}> {
    const messages = processor ? rendererMessagesOf(message) : [];
    let action: string | undefined;
    if (processor && messages.length > 0) {
      const rpc = new RendererToAgentMessageProcessor({
        catalogs: processor.catalogs,
        onAction: actionMessage => {
          action = JSON.stringify(actionMessage);
        },
        onError: errorMessage =>
          this.options.log.warn(`The renderer reported: ${JSON.stringify(errorMessage.error)}`),
      });
      for (const rendererMessage of messages) {
        try {
          const {replies} = await rpc.processMessage(rendererMessage);
          reply.sendA2ui(replies);
        } catch (error) {
          if (!(error instanceof A2uiError)) throw error;
          this.options.log.warn('A message from the renderer was not read', error);
        }
      }
    }
    const text = textOf(message);
    return {input: action ?? (text || undefined), rendererMessages: messages.length};
  }

  /** Runs the model on the input and sends its answer as it streams. */
  private async answer(
    input: string,
    contextId: string,
    processor: A2uiRequestProcessor | undefined,
    reply: Reply,
    abortSignal: AbortSignal,
  ): Promise<void> {
    const prompt = processor ? this.prompts.get(processor.catalogs[0].id)! : this.plain;
    const earlier = this.conversations.get(contextId);
    const history: MessageData[] =
      earlier?.prompt === prompt ? earlier.messages : [{role: 'system', content: [{text: prompt}]}];
    const messages: MessageData[] = [...history, {role: 'user', content: [{text: input}]}];
    const a2ui = processor?.openStream();

    const {stream, response} = this.options.ai.generateStream({
      model: this.options.model,
      messages,
      tools: this.options.tools,
      config: MODEL_CONFIG,
      abortSignal,
    });
    let modelCall: number | undefined;
    for await (const chunk of stream) {
      if (chunk.role !== 'model' || !chunk.text) continue;
      if (modelCall !== undefined && chunk.index !== modelCall) {
        // The text of two model calls, either side of a tool call, is not one run.
        if (a2ui && !a2ui.isInBlock) reply.send(feed(a2ui, '\n'));
        reply.flushText();
      }
      modelCall = chunk.index;
      if (a2ui) reply.send(feed(a2ui, chunk.text));
      else reply.holdText(chunk.text);
    }
    const result = await response;
    if (result.finishReason !== 'stop') {
      throw new Unfinished(
        `The model stopped: ${result.finishReason} ${result.finishMessage ?? ''}`,
      );
    }

    if (a2ui) {
      reply.send(close(a2ui));
      reply.flushText();
      for (const surfaceId of reply.surfacesWithoutCredit()) {
        this.options.log.warn(
          `Surface ${surfaceId} was sent without the Open Library credit, which its books need`,
        );
      }
    } else {
      reply.flushText();
      if (showsBooks(result.messages.slice(messages.length))) reply.say(PLAIN_CREDIT);
    }
    this.conversations.set(contextId, {prompt, messages: result.messages});
  }
}

/**
 * Sends a turn's parts in status updates. Each A2UI message goes out as one data part as soon
 * as the parser makes it ready. Text is held and sent whole at the next A2UI message, at the
 * end of a model call and at the end of the turn, so a sentence arrives as one part.
 */
class Reply {
  private held: string[] = [];
  /** What was sent for each surface, for the credit check. */
  private readonly surfaces = new Map<string, string[]>();

  constructor(
    private readonly bus: ExecutionEventBus,
    private readonly taskId: string,
    private readonly contextId: string,
  ) {}

  holdText(text: string): void {
    this.held.push(text);
  }

  flushText(): void {
    const text = this.held.join('').trim();
    this.held = [];
    if (text) this.publish(TaskState.TASK_STATE_WORKING, [textPart(text)]);
  }

  say(text: string): void {
    this.holdText(text);
    this.flushText();
  }

  send(parts: ResponsePart[]): void {
    for (const part of parts) {
      if (part.type === 'text') this.holdText(part.text);
      else this.sendA2ui(part.a2ui);
    }
  }

  sendA2ui(messages: AgentToRendererMessage[]): void {
    if (messages.length === 0) return;
    this.flushText();
    for (const message of messages) this.record(message);
    this.publish(TaskState.TASK_STATE_WORKING, messages.map(a2uiPart));
  }

  status(state: TaskState): void {
    this.publish(state, []);
  }

  /** Ends the task in `state`, saying `text` when there is one. */
  end(state: TaskState, text?: string): void {
    this.publish(state, text ? [textPart(text)] : []);
  }

  /** The surfaces of the turn sent without the credit's address. */
  surfacesWithoutCredit(): string[] {
    const address = JSON.stringify(CREDIT.url);
    return [...this.surfaces]
      .filter(([, sent]) => !sent.some(message => message.includes(address)))
      .map(([surfaceId]) => surfaceId);
  }

  private record(message: AgentToRendererMessage): void {
    const fields = message as Record<string, unknown>;
    for (const kind of SURFACE_MESSAGES) {
      const body = fields[kind] as {surfaceId?: unknown} | undefined;
      if (typeof body?.surfaceId !== 'string') continue;
      if (kind === 'deleteSurface') this.surfaces.delete(body.surfaceId);
      else
        this.surfaces.set(body.surfaceId, [
          ...(this.surfaces.get(body.surfaceId) ?? []),
          JSON.stringify(message),
        ]);
    }
  }

  private publish(state: TaskState, parts: Part[]): void {
    this.bus.publish(
      AgentEvent.statusUpdate({
        taskId: this.taskId,
        contextId: this.contextId,
        status: {
          state,
          message: parts.length > 0 ? this.agentMessage(parts) : undefined,
          timestamp: new Date().toISOString(),
        },
        metadata: undefined,
      }),
    );
  }

  private agentMessage(parts: Part[]): Message {
    return {
      messageId: randomUUID(),
      contextId: this.contextId,
      taskId: this.taskId,
      role: Role.ROLE_AGENT,
      parts,
      metadata: undefined,
      extensions: [],
      referenceTaskIds: [],
    };
  }
}

/** Renderer capabilities offering one catalog, the one Shelfmark chose. */
function offering(catalogId: string) {
  return {'1.0': {supportedCatalogIds: [catalogId]}};
}

function submitted({taskId, contextId, userMessage}: RequestContext): Task {
  return {
    id: taskId,
    contextId,
    status: {
      state: TaskState.TASK_STATE_SUBMITTED,
      message: undefined,
      timestamp: new Date().toISOString(),
    },
    artifacts: [],
    history: [userMessage],
    metadata: undefined,
  };
}

/** The parts a chunk makes ready. A rejected block ends the turn, after what was ready. */
function feed(stream: ResponseStream, text: string): ResponsePart[] {
  try {
    return stream.feed(text);
  } catch (error) {
    throw toRejected(error);
  }
}

function close(stream: ResponseStream): ResponsePart[] {
  try {
    return stream.close();
  } catch (error) {
    throw toRejected(error);
  }
}

function toRejected(error: unknown): unknown {
  if (!(error instanceof A2uiError)) return error;
  const partial = (error as {partialResults?: ResponsePart[]}).partialResults ?? [];
  return new Rejected(partial, {cause: error});
}

/** Whether a turn's messages hold a tool result that showed books, which the credit follows. */
function showsBooks(messages: MessageData[]): boolean {
  return messages.some(message =>
    message.content.some(part => {
      const response = part.toolResponse;
      const output = response?.output as {books?: unknown[]; id?: unknown} | undefined;
      if (response?.name === SEARCH_BOOKS) return (output?.books?.length ?? 0) > 0;
      if (response?.name === GET_BOOK) return typeof output?.id === 'string';
      return false;
    }),
  );
}
