import {Catalog} from '@a2ui/web_core/v1_0';
import {basicCatalog} from '@a2ui/web_core/catalogs/basic/v1';
import type {ReactCatalogComponent} from '@a2ui/react';
import {CATALOG_ID, CATALOG_PROTOCOL_VERSION} from './catalog-id.js';

/**
 * __DISPLAY_NAME__'s runtime catalog: the components and functions of the v1 basic catalog
 * `@a2ui/web_core` ships, re-used as-is. The bundle contributes no component mapping of its own —
 * its product identity is the Provider's token theme, not a component library.
 */
export const CATALOG = new Catalog<ReactCatalogComponent>(
  CATALOG_ID,
  CATALOG_PROTOCOL_VERSION,
  [...basicCatalog.components.values()],
  [...basicCatalog.functions.values()],
);
