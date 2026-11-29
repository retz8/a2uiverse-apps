import {Catalog} from '@a2ui/web_core/v1_0';
import type {ReactCatalogComponent} from '@a2ui/react';
import {CATALOG_ID, CATALOG_PROTOCOL_VERSION} from './catalog-id.js';
import {TextComponent} from './components/text/index.js';

/**
 * __DISPLAY_NAME__'s runtime catalog: one implementation per registry entry. The seed
 * `Text` shows the shape; each component the catalog grows is imported here and registered
 * in `catalog.registry.ts`.
 */
export const CATALOG = new Catalog<ReactCatalogComponent>(
  CATALOG_ID,
  CATALOG_PROTOCOL_VERSION,
  [TextComponent],
  [],
);
