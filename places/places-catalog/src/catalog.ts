/**
 * Gazetteer's catalog: each entry its component's Api, the tag it gives and the element class
 * `defineCustomElement` returns for its component, unchanged. The catalog defines no element: the
 * host registers each under a tag of its own and writes that tag on the entry.
 */
import {defineCustomElement} from 'vue';
import {Catalog, type WebComponentImplementation} from '@a2ui/web_core/v1_0';
import {BASIC_FUNCTIONS} from '@a2ui/web_core/catalogs/basic/v1';
import {CATALOG_ID, CATALOG_PROTOCOL_VERSION} from './catalog-id';
import {COMPONENTS} from './catalog.registry';
import Button from './components/Button.ce.vue';
import Image from './components/Image.ce.vue';
import Link from './components/Link.ce.vue';
import List from './components/List.ce.vue';
import Stack from './components/Stack.ce.vue';
import Text from './components/Text.ce.vue';

/** Each component's element class and the tag its entry gives. */
const ELEMENTS: Record<keyof typeof COMPONENTS, [CustomElementConstructor, string]> = {
  Stack: [defineCustomElement(Stack), 'gazetteer-stack'],
  List: [defineCustomElement(List), 'gazetteer-list'],
  Text: [defineCustomElement(Text), 'gazetteer-text'],
  Image: [defineCustomElement(Image), 'gazetteer-image'],
  Link: [defineCustomElement(Link), 'gazetteer-link'],
  Button: [defineCustomElement(Button), 'gazetteer-button'],
};

const components: WebComponentImplementation[] = (
  Object.keys(COMPONENTS) as (keyof typeof COMPONENTS)[]
).map(name => {
  const [element, tagName] = ELEMENTS[name];
  return {...COMPONENTS[name], tagName, element};
});

export const CATALOG = new Catalog<WebComponentImplementation>(
  CATALOG_ID,
  CATALOG_PROTOCOL_VERSION,
  components,
  BASIC_FUNCTIONS,
);
