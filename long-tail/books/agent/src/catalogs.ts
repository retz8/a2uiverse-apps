/** The two catalogs Shelfmark paints in: its own themed basic catalog, and the public basic one. */

import {fileURLToPath} from 'node:url';
import {CatalogConfig} from '@a2ui/agent';
import {basicCatalog} from '@a2ui/web_core/v1_0';

/** Shelfmark's catalog document, in its catalog package beside the agent. */
const OWN_CATALOG = fileURLToPath(
  new URL('../../books-catalog/catalogs/v1.0/catalog.json', import.meta.url),
);

export interface Catalogs {
  /** Shelfmark's own catalog, the one it paints in whenever the caller offers it. */
  own: CatalogConfig;
  /** The public basic catalog, for a caller that offers that alone. */
  basic: CatalogConfig;
}

export function loadCatalogs(): Catalogs {
  return {own: CatalogConfig.fromPath(OWN_CATALOG), basic: new CatalogConfig(basicCatalog)};
}
