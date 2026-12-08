/**
 * Florin's catalog: each entry its component's Api, the tag it gives and the element class
 * `createCustomElement` returns for its component, unchanged. The catalog defines no element: the
 * host registers each under a tag of its own and writes that tag on the entry.
 */
import {type Injector, type Type} from '@angular/core';
import {createCustomElement} from '@angular/elements';
import {Catalog, type WebComponentImplementation} from '@a2ui/web_core/v1_0';
import {BASIC_FUNCTIONS} from '@a2ui/web_core/catalogs/basic/v1';
import {CATALOG_ID, CATALOG_PROTOCOL_VERSION} from './catalog-id';
import {COMPONENTS, FUNCTIONS} from './catalog.registry';
import {CardComponent, ListComponent, StackComponent} from './components/containers';
import {ButtonComponent, NumberFieldComponent, SelectComponent} from './components/controls';
import {ItemComponent, SeparatorComponent, TextComponent} from './components/leaves';
import {convertAmount} from './functions/convert-amount';

/** Each component's Angular component and the tag its entry gives. */
const ELEMENTS: Record<keyof typeof COMPONENTS, [Type<unknown>, string]> = {
  Card: [CardComponent, 'florin-card'],
  Stack: [StackComponent, 'florin-stack'],
  List: [ListComponent, 'florin-list'],
  Text: [TextComponent, 'florin-text'],
  NumberField: [NumberFieldComponent, 'florin-number-field'],
  Select: [SelectComponent, 'florin-select'],
  Button: [ButtonComponent, 'florin-button'],
  Item: [ItemComponent, 'florin-item'],
  Separator: [SeparatorComponent, 'florin-separator'],
};

/** The catalog, its elements made in the application whose injector is given. */
export function createCatalog(injector: Injector): Catalog<WebComponentImplementation> {
  const components = (Object.keys(COMPONENTS) as (keyof typeof COMPONENTS)[]).map(name => {
    const [component, tagName] = ELEMENTS[name];
    return {
      ...COMPONENTS[name],
      tagName,
      element: createCustomElement(component, {injector}),
    } as WebComponentImplementation;
  });
  return new Catalog(CATALOG_ID, CATALOG_PROTOCOL_VERSION, components, [
    ...BASIC_FUNCTIONS,
    convertAmount,
  ]);
}

export {COMPONENTS, FUNCTIONS};
