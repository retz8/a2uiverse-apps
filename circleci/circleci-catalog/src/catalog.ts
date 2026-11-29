import {Catalog} from '@a2ui/web_core/v1_0';
import {BASIC_FUNCTIONS} from '@a2ui/web_core/catalogs/basic/v1';
import type {ReactCatalogComponent} from '@a2ui/react';
import {CATALOG_ID, CATALOG_PROTOCOL_VERSION} from './catalog-id.js';
import {COMPONENTS} from './components/index.js';

/**
 * CircleCI's runtime catalog: its own components, and the A2UI basic catalog's functions —
 * formatting, validation, logic — which belong to the protocol's runtime, not to a look.
 */
export const CATALOG = new Catalog<ReactCatalogComponent>(
  CATALOG_ID,
  CATALOG_PROTOCOL_VERSION,
  COMPONENTS,
  BASIC_FUNCTIONS,
);
