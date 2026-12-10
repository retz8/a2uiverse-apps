/**
 * The registry: every component Api and every function the catalog declares, by name. It drives
 * the catalog and the parity test that holds `catalogs/v1.0/catalog.json` to it.
 */
import {BASIC_FUNCTIONS} from '@a2ui/web_core/catalogs/basic/v1';
import {ButtonApi, ImageApi, LinkApi, ListApi, StackApi, TextApi} from './components/apis';

export const COMPONENTS = {
  Stack: StackApi,
  List: ListApi,
  Text: TextApi,
  Image: ImageApi,
  Link: LinkApi,
  Button: ButtonApi,
} as const;

/** The basic functions the host lends; Gazetteer has none of its own. */
export const FUNCTIONS = Object.fromEntries(
  BASIC_FUNCTIONS.map(implementation => [implementation.name, implementation]),
);
