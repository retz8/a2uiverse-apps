/**
 * The glue: what joins a Vue component to the universal contract. An entry's element is the class
 * `defineCustomElement` returns for its component, unchanged, and `node` is a declared prop of the
 * component. `useNode` feeds the node's props into a Vue ref through web_core's `effect` and
 * `getValue`; a Vue render never runs inside that effect, so no guarded microtask is needed.
 * `useChildElements` makes a container's children's elements by the tag each entry carries, gives
 * each its `node`, and reconciles them in place in the container's light DOM, where the
 * container's shadow root shows them through a slot.
 */
import {onMounted, onUnmounted, shallowRef, useHost, watch, type ShallowRef} from 'vue';
import {
  effect,
  getValue,
  isComponentNode,
  isWebComponentImplementation,
  registerUniversalElement,
  ResolvedBinding,
  type A2uiWebComponentElement,
  type ComponentNode,
  type NodeAction,
  type NodeProps,
  type WebComponentImplementation,
} from '@a2ui/web_core/v1_0';

/** A node's props as a Vue ref, empty until the node arrives. */
export function useNode(node: () => ComponentNode | undefined): Readonly<ShallowRef<NodeProps>> {
  const props = shallowRef<NodeProps>({});
  watch(
    node,
    (current, _previous, onCleanup) => {
      if (!current) return;
      onCleanup(
        effect(() => {
          props.value = getValue(current.props);
        }),
      );
    },
    {immediate: true},
  );
  return props;
}

/**
 * Draws `children` as the host's own children, each made by the tag its entry carries and given
 * its `node`; an element kept across an update is never detached. `role` is set on each, such as
 * `listitem` inside a list. The children are made only once the container is mounted, and the
 * elements made are taken away when it is unmounted.
 */
export function useChildElements(children: () => readonly ComponentNode[], role?: string): void {
  const host = useHost();
  // The elements made so far, by their node: bookkeeping no render reads, so not a ref.
  const elements = new Map<string, A2uiWebComponentElement>();
  onMounted(() => {
    if (!host) return;
    watch(children, next => reconcile(host, render(host, next, elements, role)), {
      immediate: true,
    });
  });
  onUnmounted(() => {
    for (const element of elements.values()) element.remove();
    elements.clear();
  });
}

function render(
  host: HTMLElement,
  children: readonly ComponentNode[],
  elements: Map<string, A2uiWebComponentElement>,
  role: string | undefined,
): A2uiWebComponentElement[] {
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
  for (const [key, element] of [...elements]) {
    if (active.has(key)) continue;
    elements.delete(key);
    element.remove();
  }
  return drawn;
}

/**
 * Puts `next` in order among the host's children, moving only what is out of place and passing
 * over every node the glue did not make.
 */
function reconcile(host: HTMLElement, next: readonly Node[]): void {
  let cursor: ChildNode | null = host.firstChild;
  for (const node of next) {
    while (cursor && cursor !== node && !next.includes(cursor)) cursor = cursor.nextSibling;
    if (cursor === node) {
      cursor = cursor.nextSibling;
    } else {
      host.insertBefore(node, cursor);
    }
  }
}

/**
 * Hides the host while `empty` holds, so a leaf that draws nothing takes no room, and no gap,
 * in the stack around it.
 */
export function useHiddenWhenEmpty(empty: () => boolean): void {
  const host = useHost();
  watch(empty, hidden => host?.toggleAttribute('hidden', hidden), {immediate: true});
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
