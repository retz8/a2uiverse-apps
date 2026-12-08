/**
 * The registry: every component Api and every function the catalog declares, by name. It drives
 * the catalog and the parity test that holds `catalogs/v1.0/catalog.json` to it.
 */
import {BASIC_FUNCTIONS} from '@a2ui/web_core/catalogs/basic/v1';
import {CardApi, ListApi, StackApi} from './components/containers';
import {ButtonApi, NumberFieldApi, SelectApi} from './components/controls';
import {ItemApi, SeparatorApi, TextApi} from './components/leaves';
import {convertAmount} from './functions/convert-amount';

export const COMPONENTS = {
  Card: CardApi,
  Stack: StackApi,
  List: ListApi,
  Text: TextApi,
  NumberField: NumberFieldApi,
  Select: SelectApi,
  Button: ButtonApi,
  Item: ItemApi,
  Separator: SeparatorApi,
} as const;

/** The basic functions the host lends, and the one of Florin's own. */
export const FUNCTIONS = Object.fromEntries(
  [...BASIC_FUNCTIONS, convertAmount].map(implementation => [implementation.name, implementation]),
);
