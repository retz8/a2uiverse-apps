/**
 * The glue: what joins an Angular component to the universal contract, as upstream's guide to
 * universal components writes it. An entry's element is the class `createCustomElement` returns,
 * and `node` is an input of its component. The component subscribes to `node.props` with `effect`
 * and `getValue`, rendering in a guarded microtask so child signal reads during connect do not
 * attach to the parent effect; a container creates each child's element by the tag its catalog
 * entry carries, gives it its `node`, and reconciles its children in place with `insertBefore` and
 * `remove`, so an element kept across an update is never detached. Every element marks itself
 * with the class Florin's styles select it by, and marks its frame, the nearest ancestor carrying
 * `data-catalog-build`, with `dark` while the operating system's setting is dark: Spartan UI's dark
 * theme is written on `:root.dark`, which the host reads as the frame.
 */
import {DestroyRef, Directive, ElementRef, effect, inject, input, signal} from '@angular/core';
import {
  effect as a2uiEffect,
  getValue,
  isComponentNode,
  isWebComponentImplementation,
  isWritable,
  registerUniversalElement,
  ResolvedBinding,
  type A2uiWebComponentElement,
  type ComponentNode,
  type NodeAction,
  type NodeProps,
  type WebComponentImplementation,
} from '@a2ui/web_core/v1_0';

/**
 * Subscribes to a node's props and hands each new value to `render`, a microtask after it
 * changes. Returns the function that stops the subscription.
 */
export function subscribeProps(
  node: ComponentNode,
  render: (props: NodeProps) => void,
): () => void {
  let active = true;
  let pending = false;
  let latest: NodeProps | undefined;
  const stop = a2uiEffect(() => {
    latest = getValue(node.props);
    if (pending) return;
    pending = true;
    queueMicrotask(() => {
      pending = false;
      if (active && latest !== undefined) render(latest);
    });
  });
  return () => {
    active = false;
    stop();
  };
}

/** A prop's resolved value, with its binding taken off. */
export function valueOf(prop: unknown): unknown {
  return prop instanceof ResolvedBinding ? prop.value : prop;
}

/** A prop as text: a string as it is, a finite number in its plain form, anything else empty. */
export function textOf(prop: unknown): string {
  const value = valueOf(prop);
  if (typeof value === 'string') return value;
  if (typeof value === 'number' && Number.isFinite(value)) return String(value);
  return '';
}

/** A prop as a number, or undefined when it holds none. */
export function numberOf(prop: unknown): number | undefined {
  const value = valueOf(prop);
  if (typeof value === 'number' && Number.isFinite(value)) return value;
  if (typeof value === 'string' && value.trim() !== '') {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : undefined;
  }
  return undefined;
}

/** The write into the data model a two-way bound prop carries, or undefined for a literal. */
export function writerOf<T>(prop: unknown): ((value: T) => void) | undefined {
  return prop instanceof ResolvedBinding && isWritable(prop)
    ? (prop.set as (value: T) => void)
    : undefined;
}

/** A resolved action prop, or undefined when the component carries none. */
export function actionOf(prop: unknown): NodeAction | undefined {
  return typeof prop === 'function' ? (prop as NodeAction) : undefined;
}

/** A child list prop's nodes, leaving out a child still on its way or already let go. */
export function childrenOf(prop: unknown): ComponentNode[] {
  const value = valueOf(prop);
  if (!Array.isArray(value)) return [];
  return value.filter(
    (child): child is ComponentNode =>
      isComponentNode(child) && !child.isPlaceholder && !child.disposed,
  );
}

/** The class every Florin element carries. */
export const ELEMENT_CLASS = 'florin';

const DARK = '(prefers-color-scheme: dark)';

/** The attribute the host puts on the frame it draws a catalog's build in. */
const FRAME = '[data-catalog-build]';

@Directive({host: {class: ELEMENT_CLASS}})
export abstract class FlorinElement {
  /** The node the host assigns the element: its properties, its children and its bindings. */
  readonly node = input<ComponentNode | undefined>(undefined);

  /** The node's props as last resolved; empty until the node arrives. */
  protected readonly props = signal<NodeProps>({});

  protected readonly host: HTMLElement = inject(ElementRef<HTMLElement>).nativeElement;

  constructor() {
    effect(onCleanup => {
      const node = this.node();
      if (!node) return;
      onCleanup(subscribeProps(node, props => this.props.set(props)));
    });
    this.followColorScheme();
  }

  private followColorScheme(): void {
    const media = this.host.ownerDocument.defaultView?.matchMedia?.(DARK);
    if (!media) return;
    const apply = () => this.host.closest(FRAME)?.classList.toggle('dark', media.matches);
    apply();
    media.addEventListener('change', apply);
    inject(DestroyRef).onDestroy(() => media.removeEventListener('change', apply));
  }
}

@Directive({selector: '[florinChildren]'})
export class ChildElements {
  /** The child nodes to draw, in order. */
  readonly florinChildren = input.required<readonly ComponentNode[]>();

  /** A role each child element takes, such as `listitem` inside a list. */
  readonly childRole = input<string | undefined>(undefined);

  private readonly host: HTMLElement = inject(ElementRef<HTMLElement>).nativeElement;
  private readonly elements = new Map<string, A2uiWebComponentElement>();

  constructor() {
    effect(() => this.reconcile(this.render(this.florinChildren())));
  }

  private render(children: readonly ComponentNode[]): A2uiWebComponentElement[] {
    const active = new Set<string>();
    const elements: A2uiWebComponentElement[] = [];
    const role = this.childRole();
    for (const child of children) {
      const impl = child.impl as Partial<WebComponentImplementation> | undefined;
      const tagName = impl?.tagName;
      if (!tagName) continue;
      if (isWebComponentImplementation(impl)) registerUniversalElement(impl);
      active.add(child.instanceId);
      let element = this.elements.get(child.instanceId);
      if (!element || element.localName !== tagName) {
        element = this.host.ownerDocument.createElement(tagName) as A2uiWebComponentElement;
        this.elements.set(child.instanceId, element);
      }
      if (role) element.setAttribute('role', role);
      element.node = child;
      elements.push(element);
    }
    for (const key of [...this.elements.keys()]) {
      if (!active.has(key)) this.elements.delete(key);
    }
    return elements;
  }

  private reconcile(next: readonly Node[]): void {
    let cursor: ChildNode | null = this.host.firstChild;
    for (const node of next) {
      if (cursor === node) {
        cursor = cursor.nextSibling;
      } else {
        this.host.insertBefore(node, cursor);
      }
    }
    while (cursor) {
      const stale = cursor;
      cursor = cursor.nextSibling;
      stale.remove();
    }
  }
}
