/** The catalog's two faces stay in lockstep: catalog.json ↔ runtime CATALOG. */
import {readFileSync} from 'node:fs';
import {expect, test} from 'vitest';
import {CATALOG} from './catalog';
import {CATALOG_ID} from './catalog-id';

type Document = {
  $id: string;
  catalogId: string;
  protocolVersion: string;
  components: Record<string, unknown>;
  functions: Record<string, unknown>;
  $defs: Record<string, unknown>;
};

// Paths from the package root (vitest's cwd); import.meta.url is http-scheme under jsdom.
const schema = JSON.parse(readFileSync('catalogs/v1.0/catalog.json', 'utf8')) as Document;

/** The v1 basic catalog document the pinned `@a2ui/web_core` ships. */
const published = JSON.parse(
  readFileSync('node_modules/@a2ui/web_core/src/v1_0/schemas/catalogs/basic/catalog.json', 'utf8'),
) as Document;

/**
 * This assertion is also the upstream-drift detector: the document is a checked-in copy of the
 * pinned `@a2ui/web_core`'s v1 basic catalog document. A mismatch almost always means the pin
 * moved and `catalogs/v1.0/catalog.json` needs refreshing from it.
 */
const DRIFT_HINT =
  'the pinned @a2ui/web_core v1 basic catalog and the checked-in catalog.json disagree. ' +
  'Copy its components, functions and $defs into catalog.json again.';

test('catalog id matches the schema', () => {
  expect(CATALOG.id).toBe(CATALOG_ID);
  expect(schema.$id).toBe(CATALOG_ID);
  expect(schema.catalogId).toBe(CATALOG_ID);
  expect(schema.protocolVersion).toBe('1.0');
});

test('the document’s components, functions and $defs are the published v1 basic catalog’s', () => {
  for (const block of ['components', 'functions', '$defs'] as const) {
    expect(schema[block], `${block}: ${DRIFT_HINT}`).toEqual(published[block]);
  }
});

test('the document’s own fields are its identity and its protocol version', () => {
  expect(Object.keys(schema).sort()).toEqual(
    [
      '$schema',
      '$id',
      'protocolVersion',
      'title',
      'description',
      'catalogId',
      'components',
      'functions',
      '$defs',
    ].sort(),
  );
});

test('every schema component has an implementation and vice versa', () => {
  expect([...CATALOG.components.keys()].sort()).toEqual(Object.keys(schema.components).sort());
});

test('every schema function has an implementation and vice versa', () => {
  // Less the system functions (`@index`), which no catalog document declares.
  expect([...CATALOG.functions.keys()].filter(name => !name.startsWith('@')).sort()).toEqual(
    Object.keys(schema.functions).sort(),
  );
});
