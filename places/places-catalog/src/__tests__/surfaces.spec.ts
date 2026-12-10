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
import kyoto from '../../../agent/app/knowledge/examples/places-in-a-city.json';
import more from '../../../agent/app/knowledge/examples/answer-more-places.json';
import {CATALOG} from '../catalog';

const SURFACE = 'places-kyoto';

beforeAll(() => {
  for (const entry of CATALOG.components.values()) registerUniversalElement(entry);
});

afterEach(() => document.body.replaceChildren());

/** Lets Vue mount each element's component and draw. */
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
  // As `@a2ui/react` does: the element is inserted, then given its node.
  document.body.append(element);
  element.node = root;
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

const text = (selector: string, root: ParentNode = document) =>
  deep(selector, root).map(element => element.textContent?.trim());

/** The rows of the places: the list's own children. */
const rows = () => [...document.querySelector('gazetteer-list')!.children];

describe('a city’s places to see', () => {
  it('is drawn whole, each element under the tag its entry gives, in its own shadow root', async () => {
    const {element} = await draw(kyoto.messages);
    expect(element.localName).toBe('gazetteer-stack');
    for (const tag of ['stack', 'list', 'text', 'image', 'link', 'button']) {
      const elements = document.querySelectorAll(`gazetteer-${tag}`);
      expect(elements.length, tag).toBeGreaterThan(0);
      for (const each of elements) expect(each.shadowRoot?.mode, tag).toBe('open');
    }
    expect(text('h2')).toEqual(['Kyoto']);
    expect(text('p.quiet')).toEqual(['City in the Kansai region of Japan']);
    expect(text('a.name').slice(0, 3)).toEqual([
      'Kyoto University',
      'Fushimi Inari-taisha',
      'Yasaka Shrine',
    ]);
  });

  it('stands a container’s children in its light DOM, behind a slot', async () => {
    await draw(kyoto.messages);
    expect(rows().map(child => child.localName)).toEqual(Array(8).fill('gazetteer-stack'));
    expect(rows()[0]!.getAttribute('role')).toBe('listitem');
    expect(
      document.querySelector('gazetteer-list')!.shadowRoot!.querySelector('slot'),
    ).not.toBeNull();
    // Every Gazetteer element is reached from the light DOM, as the client's navigation walks it.
    expect(document.querySelectorAll('gazetteer-link')).toHaveLength(8 * 2 + 1);
  });

  it('opens a place’s Wikipedia page in a new tab, sending nothing', async () => {
    const {actions} = await draw(kyoto.messages);
    const name = deep('a.name')[5] as HTMLAnchorElement;
    expect(name.textContent).toBe('Kiyomizu-dera');
    expect(name.href).toBe('https://en.wikipedia.org/wiki/Kiyomizu-dera');
    expect(name.target).toBe('_blank');
    expect(name.rel).toBe('noopener noreferrer');
    name.addEventListener('click', event => event.preventDefault());
    name.click();
    await settle();
    expect(actions).toHaveLength(0);
  });

  it('shows a place’s free photo with its credit, opening the photo’s page', async () => {
    await draw(kyoto.messages);
    const kiyomizu = rows()[5]!;
    const image = deep('img', kiyomizu)[0] as HTMLImageElement;
    expect(image.src).toContain('/250px-Kiyomizu.jpg');
    expect(image.alt).toBe('Kiyomizu-dera');
    const credit = deep('a.quiet', kiyomizu)[0] as HTMLAnchorElement;
    expect(credit.textContent).toBe('Photo: Jordy Meow, CC BY-SA 3.0');
    expect(credit.href).toBe('https://commons.wikimedia.org/wiki/File:Kiyomizu.jpg');
    expect(text('a.quiet', rows()[2]!)).toEqual(['Photo on Wikimedia Commons, CC BY-SA 3.0']);
  });

  it('draws a place with no free photo without one, its photo and credit taking no room', async () => {
    await draw(kyoto.messages);
    const ritsumeikan = rows()[4]!;
    expect(text('a.name', ritsumeikan)).toEqual(['Ritsumeikan University']);
    expect(deep('img', ritsumeikan)).toHaveLength(0);
    expect(ritsumeikan.querySelector('gazetteer-image')!.hasAttribute('hidden')).toBe(true);
    const links = ritsumeikan.querySelectorAll('gazetteer-link');
    expect([...links].map(link => link.hasAttribute('hidden'))).toEqual([false, true]);
  });

  it('credits Wikipedia’s text under the list, linked to its licence', async () => {
    await draw(kyoto.messages);
    const quiet = deep('a.quiet');
    const line = quiet[quiet.length - 1] as HTMLAnchorElement;
    expect(line.textContent).toBe('Text from Wikipedia, under CC BY-SA 4.0');
    expect(line.href).toBe('https://creativecommons.org/licenses/by-sa/4.0/');
  });

  it('sends More places with the search and where its next places start', async () => {
    const {actions} = await draw(kyoto.messages);
    const button = deep('button')[0] as HTMLButtonElement;
    expect(button.textContent).toBe('More places');
    button.click();
    await settle();
    expect(actions).toEqual([
      {
        name: 'more-places',
        context: {
          category: 'Tourist attractions in Kyoto',
          latitude: 35.01161,
          longitude: 135.76811,
          offset: 8,
        },
      },
    ]);
  });

  it('takes the answer to More places in place: the new rows added, the ones there kept', async () => {
    const {processor, element} = await draw(kyoto.messages);
    const first = rows()[0];
    processor.processMessages(more.messages as AgentToRendererMessage[]);
    await settle();
    expect(document.querySelector('gazetteer-stack')).toBe(element);
    expect(rows()).toHaveLength(16);
    expect(rows()[0]).toBe(first);
    expect(text('a.name', rows()[8]!)).toEqual(['Heian Palace']);
    // No more places follow: the button is gone.
    expect(deep('button')).toHaveLength(0);
    expect(document.querySelector('gazetteer-button')!.hasAttribute('hidden')).toBe(true);
  });

  it('writes nothing into the document’s head or its adopted stylesheets', async () => {
    await draw(kyoto.messages);
    expect(document.head.children).toHaveLength(0);
    expect(document.adoptedStyleSheets).toHaveLength(0);
    for (const each of document.querySelectorAll('gazetteer-link')) {
      expect(each.shadowRoot!.querySelector('style')).not.toBeNull();
    }
  });

  it('gives each element’s node back, and copies no attribute of its host inside', async () => {
    const {element} = await draw(kyoto.messages);
    const name = rows()[0]!.querySelector('gazetteer-link') as A2uiWebComponentElement;
    expect(name.node?.componentId).toBe('name');
    name.setAttribute('tabindex', '-1');
    await settle();
    expect(name.shadowRoot!.querySelector('[tabindex]')).toBeNull();
    expect(element.node).toBeDefined();
  });

  it('draws a container’s children once when it is taken off the page and put back', async () => {
    const {element} = await draw(kyoto.messages);
    element.remove();
    await settle();
    document.body.append(element);
    await settle();
    expect(rows()).toHaveLength(8);
    expect(document.querySelectorAll('gazetteer-list')).toHaveLength(1);
    expect(text('a.name')).toHaveLength(8);
  });
});
