/**
 * Redletter's catalog: each entry its component's Api, the tag it gives and the element class
 * Svelte's compiler makes for its component, unchanged. The catalog defines no element: the host
 * registers each under a tag of its own and writes that tag on the entry.
 */
import type {Component} from 'svelte';
import {Catalog, type WebComponentImplementation} from '@a2ui/web_core/v1_0';
import {BASIC_FUNCTIONS} from '@a2ui/web_core/catalogs/basic/v1';
import {CATALOG_ID, CATALOG_PROTOCOL_VERSION} from './catalog-id';
import {COMPONENTS} from './catalog.registry';
import Disclosure from './components/Disclosure.svelte';
import Item from './components/Item.svelte';
import List from './components/List.svelte';
import Select from './components/Select.svelte';
import Stack from './components/Stack.svelte';
import Text from './components/Text.svelte';

/** A component compiled with the custom element option: its element class rides on it. */
type CustomElementComponent = Component<never> & {element: CustomElementConstructor};

/** Each component's Svelte component and the tag its entry gives. */
const ELEMENTS: Record<keyof typeof COMPONENTS, [Component<never>, string]> = {
  Stack: [Stack, 'redletter-stack'],
  List: [List, 'redletter-list'],
  Disclosure: [Disclosure, 'redletter-disclosure'],
  Text: [Text, 'redletter-text'],
  Select: [Select, 'redletter-select'],
  Item: [Item, 'redletter-item'],
};

const components = (Object.keys(COMPONENTS) as (keyof typeof COMPONENTS)[]).map(name => {
  const [component, tagName] = ELEMENTS[name];
  return {
    ...COMPONENTS[name],
    tagName,
    element: (component as CustomElementComponent).element,
  } as WebComponentImplementation;
});

export const CATALOG = new Catalog<WebComponentImplementation>(
  CATALOG_ID,
  CATALOG_PROTOCOL_VERSION,
  components,
  BASIC_FUNCTIONS,
);
