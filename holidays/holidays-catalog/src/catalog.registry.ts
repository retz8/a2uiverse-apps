/**
 * The registry: every component Api and every function the catalog declares, by name. It drives
 * the catalog and the parity test that holds `catalogs/v1.0/catalog.json` to it.
 */
import {BASIC_FUNCTIONS} from '@a2ui/web_core/catalogs/basic/v1';
import {DisclosureApi, ItemApi, ListApi, SelectApi, StackApi, TextApi} from './components/apis';

export const COMPONENTS = {
  Stack: StackApi,
  List: ListApi,
  Disclosure: DisclosureApi,
  Text: TextApi,
  Select: SelectApi,
  Item: ItemApi,
} as const;

/** The basic functions the host lends; Redletter has none of its own. */
export const FUNCTIONS = Object.fromEntries(
  BASIC_FUNCTIONS.map(implementation => [implementation.name, implementation]),
);
