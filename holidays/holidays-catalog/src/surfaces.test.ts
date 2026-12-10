/**
 * The agent's screens drawn in the catalog: its examples, through the real A2UI runtime, each
 * element made by the tag its entry gives and given its `node`, as a host draws a universal
 * component. Each element draws in its own shadow root; a container's children stand in its
 * light DOM.
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {
  type A2uiWebComponentElement,
  type AgentToRendererMessage,
  type ComponentNode,
  getValue,
  MessageProcessor,
  NodeResolver,
  registerUniversalElement,
  type WebComponentImplementation,
} from '@a2ui/web_core/v1_0';
import germany from '../../agent/app/knowledge/examples/days-in-a-country.json';
import chosen from '../../agent/app/knowledge/examples/answer-a-country-chosen.json';
import {CATALOG} from './catalog';

const SURFACE = 'holidays-germany';

beforeAll(() => {
  for (const entry of CATALOG.components.values()) registerUniversalElement(entry);
});

afterEach(() => document.body.replaceChildren());

/** Lets Svelte make each element's component, a microtask after it is connected, and draw. */
async function settle(): Promise<void> {
  for (let i = 0; i < 6; i++) await new Promise(resolve => setTimeout(resolve, 5));
}

async function draw(messages: unknown[]) {
  const actions: {name: string; context: Record<string, unknown>}[] = [];
  const processor = new MessageProcessor([CATALOG], async action => {
    const event = action as unknown as {name: string; context: Record<string, unknown>};
    actions.push({name: event.name, context: event.context});
  });
  processor.processMessages(messages as AgentToRendererMessage[]);
  const surface = processor.model.getSurface(SURFACE)!;
  const root = getValue(new NodeResolver(surface).rootNode) as ComponentNode;
  const element = document.createElement(
    (root.impl as WebComponentImplementation).tagName,
  ) as A2uiWebComponentElement;
  element.node = root;
  document.body.append(element);
  await settle();
  return {processor, element, actions};
}

/** Every element matching `selector` in the document and in every shadow root under it. */
function deep(selector: string, root: ParentNode = document): Element[] {
  const found = [...root.querySelectorAll(selector)];
  for (const element of root.querySelectorAll('*')) {
    if (element.shadowRoot) found.push(...deep(selector, element.shadowRoot));
  }
  return found;
}

const text = (selector: string) => deep(selector).map(element => element.textContent?.trim());

/** The rows of the list of the days asked about, the root stack's second child. */
const dayRows = () => [...document.querySelectorAll('redletter-stack > redletter-list')][0]!;

describe('a country’s holidays over the days asked about', () => {
  it('is drawn whole, each element under the tag its entry gives, in its own shadow root', async () => {
    const {element} = await draw(germany.messages);
    expect(element.localName).toBe('redletter-stack');
    for (const tag of ['stack', 'list', 'disclosure', 'text', 'select', 'item']) {
      const elements = document.querySelectorAll(`redletter-${tag}`);
      expect(elements.length, tag).toBeGreaterThan(0);
      for (const each of elements) expect(each.shadowRoot?.mode, tag).toBe('open');
    }
    expect(text('h2')).toEqual(['1 to 10 May 2027']);
    expect(text('.mark').slice(0, 2)).toEqual(['Sat 1 May', 'Thu 6 May']);
    expect(text('.title').slice(0, 2)).toEqual(['Labour Day', 'Ascension Day']);
  });

  it('stands a container’s children in its light DOM, behind a slot', async () => {
    await draw(germany.messages);
    const rows = dayRows();
    expect([...rows.children].map(child => child.localName)).toEqual([
      'redletter-item',
      'redletter-item',
    ]);
    expect(rows.children[0]!.getAttribute('role')).toBe('listitem');
    expect(rows.shadowRoot!.querySelector('slot')).not.toBeNull();
    // Every Redletter element is reached from the light DOM, as the client's navigation walks it.
    expect(document.querySelectorAll('redletter-item')).toHaveLength(2 + 19);
  });

  it('counts the year in the disclosure’s summary, its rows closed beneath it', async () => {
    await draw(germany.messages);
    expect(text('summary')).toEqual(['19 public holidays in 2027']);
    const details = deep('details')[0] as HTMLDetailsElement;
    expect(details.open).toBe(false);
    expect(document.querySelectorAll('redletter-disclosure redletter-item')).toHaveLength(19);
  });

  it('opens the year in the renderer, sending nothing', async () => {
    const {actions} = await draw(germany.messages);
    (deep('summary')[0] as HTMLElement).click();
    await settle();
    expect((deep('details')[0] as HTMLDetailsElement).open).toBe(true);
    expect(actions).toHaveLength(0);
  });

  it('draws a regional holiday’s regions as a quiet second line', async () => {
    await draw(germany.messages);
    expect(text('.note')).toContain('In some regions only: DE-BW, DE-BY, DE-ST');
  });

  it('draws nothing for the line of days with no holiday while there are rows', async () => {
    await draw(germany.messages);
    const none = document.querySelectorAll('redletter-stack > redletter-text')[0]!;
    expect(none.shadowRoot!.querySelector('p')).toBeNull();
  });

  it('writes the country chosen, then sends it with the same days', async () => {
    const {processor, actions} = await draw(germany.messages);
    const select = deep('select')[0] as HTMLSelectElement;
    expect(select.value).toBe('DE');
    select.value = 'US';
    select.dispatchEvent(new Event('change', {bubbles: true}));
    await settle();
    expect(processor.model.getSurface(SURFACE)!.dataModel.get('/choice')).toBe('US');
    expect(actions).toEqual([
      {
        name: 'choose-country',
        context: {country: 'US', start: '2027-05-01', end: '2027-05-10'},
      },
    ]);
  });

  it('takes the answer to a country chosen in place', async () => {
    const {processor, element} = await draw(germany.messages);
    processor.processMessages(chosen.messages as AgentToRendererMessage[]);
    await settle();
    expect(document.querySelector('redletter-stack')).toBe(element);
    expect(dayRows().children).toHaveLength(0);
    expect(text('p')).toContain(
      'No public holidays in these days. The next is Memorial Day, on Mon 31 May 2027.',
    );
    expect(text('summary')).toEqual(['13 public holidays in 2027']);
    expect((deep('select')[0] as HTMLSelectElement).value).toBe('US');
  });

  it('writes nothing into the document’s head or its adopted stylesheets', async () => {
    await draw(germany.messages);
    expect(document.head.children).toHaveLength(0);
    expect(document.adoptedStyleSheets).toHaveLength(0);
    expect(
      document.querySelectorAll('redletter-item')[0]!.shadowRoot!.querySelector('style'),
    ).not.toBeNull();
  });
});
