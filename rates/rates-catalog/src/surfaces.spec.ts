/**
 * The agent's screens drawn in the catalog: its examples, through the real A2UI runtime, each
 * element made by the tag its entry gives and given its `node`, as a host draws a universal
 * component.
 */
import {OverlayPositionBuilder} from '@angular/cdk/overlay';
import {createApplication} from '@angular/platform-browser';
import {
  type A2uiWebComponentElement,
  type AgentToRendererMessage,
  type Catalog,
  type ComponentNode,
  getValue,
  MessageProcessor,
  NodeResolver,
  registerUniversalElement,
  type WebComponentImplementation,
} from '@a2ui/web_core/v1_0';
import converter from '../../agent/app/knowledge/examples/convert-an-amount.json';
import swap from '../../agent/app/knowledge/examples/answer-a-swap.json';
import {createCatalog} from './catalog';
import {InlineOverlayPositionBuilder} from './overlay';

let catalog: Catalog<WebComponentImplementation>;

// What the select's list asks of the browser that jsdom does not have.
globalThis.ResizeObserver ??= class {
  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
};
Element.prototype.scrollIntoView ??= () => {};

beforeAll(async () => {
  const application = await createApplication({
    providers: [{provide: OverlayPositionBuilder, useClass: InlineOverlayPositionBuilder}],
  });
  catalog = createCatalog(application.injector);
  for (const entry of catalog.components.values()) registerUniversalElement(entry);
});

afterEach(() => document.body.replaceChildren());

/** Lets the props' microtask, Angular's change detection and the children's own run. */
async function settle(): Promise<void> {
  for (let i = 0; i < 6; i++) await new Promise(resolve => setTimeout(resolve, 10));
}

async function draw(messages: unknown[], parent: HTMLElement = document.body) {
  const actions: {name: string; context: Record<string, unknown>}[] = [];
  const processor = new MessageProcessor([catalog], async action => {
    const event = action as unknown as {name: string; context: Record<string, unknown>};
    actions.push({name: event.name, context: event.context});
  });
  processor.processMessages(messages as AgentToRendererMessage[]);
  const surface = processor.model.getSurface('converter')!;
  const root = getValue(new NodeResolver(surface).rootNode) as ComponentNode;
  const element = document.createElement(
    (root.impl as WebComponentImplementation).tagName,
  ) as A2uiWebComponentElement;
  element.node = root;
  parent.append(element);
  await settle();
  return {processor, element, actions};
}

const text = (selector: string) =>
  [...document.querySelectorAll(selector)].map(element => element.textContent?.trim());

describe('the converter', () => {
  it('is drawn whole, each element under the tag its entry gives', async () => {
    const {element} = await draw(converter.messages);
    expect(element.localName).toBe('florin-card');
    expect(element.classList).toContain('florin');
    expect(text('[data-slot=card-title]')).toEqual(['GBP to JPY']);
    expect(document.querySelectorAll('florin-select')).toHaveLength(2);
    expect(document.querySelectorAll('florin-item')).toHaveLength(7);
    expect(text('florin-item [data-slot=item-title]')[0]).toBe('Tue 8 Dec');
    expect(text('florin-text p')).toContain('Rates from Frankfurter');
  });

  it('shows the amount converted at the pair’s rate', async () => {
    await draw(converter.messages);
    const rate = (converter.messages[1] as {updateDataModel: {value: {quote: {rate: number}}}})
      .updateDataModel.value.quote.rate;
    const figure = document.querySelector('florin-text p.text-3xl')!;
    const expected = new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'JPY',
      minimumFractionDigits: 2,
    }).format(250 * rate);
    expect(figure.textContent).toBe(expected);
  });

  it('recomputes the result in the renderer as an amount is typed', async () => {
    const {processor, actions} = await draw(converter.messages);
    const field = document.querySelector<HTMLInputElement>('florin-number-field input')!;
    expect(field.value).toBe('250');
    const before = document.querySelector('florin-text p.text-3xl')!.textContent;
    field.value = '1000';
    field.dispatchEvent(new Event('input'));
    await settle();
    expect(processor.model.getSurface('converter')!.dataModel.get('/amount')).toBe(1000);
    expect(document.querySelector('florin-text p.text-3xl')!.textContent).not.toBe(before);
    expect(actions).toHaveLength(0);
  });

  it('sends the swap with the pair on screen', async () => {
    const {actions} = await draw(converter.messages);
    document.querySelector<HTMLButtonElement>('florin-button button')!.click();
    await settle();
    expect(actions).toEqual([{name: 'swap-currencies', context: {from: 'GBP', to: 'JPY'}}]);
  });

  it('takes the answer to a press in place, its rows kept as elements', async () => {
    const {processor} = await draw(converter.messages);
    const firstRow = document.querySelector('florin-item');
    processor.processMessages(swap.messages as AgentToRendererMessage[]);
    await settle();
    expect(text('[data-slot=card-title]')).toEqual(['JPY to GBP']);
    expect(document.querySelector('florin-item')).toBe(firstRow);
    expect(document.querySelector<HTMLInputElement>('florin-number-field input')!.value).toBe(
      '250',
    );
  });

  it('writes the currency chosen, then sends it', async () => {
    const {processor, actions} = await draw(converter.messages);
    document.querySelector<HTMLButtonElement>('florin-select [data-slot=select-trigger]')!.click();
    await settle();
    const option = [...document.querySelectorAll<HTMLElement>('hlm-select-item')].find(item =>
      item.textContent?.includes('KRW'),
    )!;
    option.click();
    await settle();
    expect(processor.model.getSurface('converter')!.dataModel.get('/choice/from')).toBe('KRW');
    expect(actions).toEqual([{name: 'choose-currency', context: {from: 'KRW', to: 'JPY'}}]);
  });
});

describe('the dark setting', () => {
  let dark: boolean;
  const listeners = new Set<() => void>();
  const original = window.matchMedia;

  beforeEach(() => {
    dark = true;
    listeners.clear();
    window.matchMedia = (query: string) =>
      ({
        media: query,
        get matches() {
          return query === '(prefers-color-scheme: dark)' && dark;
        },
        addEventListener: (_: string, listener: () => void) => listeners.add(listener),
        removeEventListener: (_: string, listener: () => void) => listeners.delete(listener),
      }) as unknown as MediaQueryList;
  });

  afterEach(() => {
    window.matchMedia = original;
  });

  function frame(): HTMLElement {
    const element = document.createElement('div');
    element.setAttribute('data-catalog-build', 'florin');
    document.body.append(element);
    return element;
  }

  it('marks the frame, not the elements, while the operating system is dark', async () => {
    const inside = frame();
    await draw(converter.messages, inside);
    expect(inside.classList).toContain('dark');
    expect(document.querySelectorAll('.florin.dark')).toHaveLength(0);
  });

  it('takes the mark off when the setting turns light', async () => {
    const inside = frame();
    await draw(converter.messages, inside);
    dark = false;
    for (const listener of listeners) listener();
    expect(inside.classList).not.toContain('dark');
  });

  it('marks nothing outside a frame', async () => {
    await draw(converter.messages);
    expect(document.documentElement.classList).not.toContain('dark');
    expect(document.querySelectorAll('.dark')).toHaveLength(0);
  });
});
