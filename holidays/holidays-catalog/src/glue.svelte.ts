/**
 * The glue: what joins a Svelte component to the universal contract. An entry's element is the
 * class Svelte's compiler makes for its component, unchanged, and `node` is a prop of the
 * component. `nodeProps` feeds the node's props into Svelte state through web_core's `effect` and
 * `getValue`; a Svelte render never runs inside that effect, so no guarded microtask is needed.
 * `childElements` makes a container's children's elements by the tag each entry carries, gives
 * each its `node`, and reconciles them in place in the container's light DOM, where the
 * container's shadow root shows them through a slot.
 */
import {
  effect,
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

/** A node's props as Svelte state, empty until the node arrives. */
export function nodeProps(node: () => ComponentNode | undefined): {readonly current: NodeProps} {
  let props = $state.raw<NodeProps>({});
  $effect(() => {
    const current = node();
    if (!current) return;
    return effect(() => {
      props = getValue(current.props);
    });
  });
  return {
    get current() {
      return props;
    },
  };
}

/**
 * Draws `children` as the host's own children, each made by the tag its entry carries and given
 * its `node`; an element kept across an update is never detached. `role` is set on each, such as
 * `listitem` inside a list.
 */
export function childElements(
  host: HTMLElement,
  children: () => readonly ComponentNode[],
  role?: string,
): void {
  // The elements made so far, by their node: bookkeeping no render reads, so not Svelte state.
  // eslint-disable-next-line svelte/prefer-svelte-reactivity
  const elements = new Map<string, A2uiWebComponentElement>();
  $effect(() => reconcile(host, render(host, children(), elements, role)));
}

function render(
  host: HTMLElement,
  children: readonly ComponentNode[],
  elements: Map<string, A2uiWebComponentElement>,
  role: string | undefined,
): A2uiWebComponentElement[] {
  // eslint-disable-next-line svelte/prefer-svelte-reactivity -- a local tally, not state
  const active = new Set<string>();
  const drawn: A2uiWebComponentElement[] = [];
  for (const child of children) {
    const impl = child.impl as Partial<WebComponentImplementation> | undefined;
    const tagName = impl?.tagName;
    if (!tagName) continue;
    if (isWebComponentImplementation(impl)) registerUniversalElement(impl);
    active.add(child.instanceId);
    let element = elements.get(child.instanceId);
    if (!element || element.localName !== tagName) {
      element = host.ownerDocument.createElement(tagName) as A2uiWebComponentElement;
      elements.set(child.instanceId, element);
    }
    if (role) element.setAttribute('role', role);
    element.node = child;
    drawn.push(element);
  }
  for (const key of [...elements.keys()]) {
    if (!active.has(key)) elements.delete(key);
  }
  return drawn;
}

function reconcile(host: HTMLElement, next: readonly Node[]): void {
  let cursor: ChildNode | null = host.firstChild;
  for (const node of next) {
    if (cursor === node) {
      cursor = cursor.nextSibling;
    } else {
      host.insertBefore(node, cursor);
    }
  }
  while (cursor) {
    const stale = cursor;
    cursor = cursor.nextSibling;
    stale.remove();
  }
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
