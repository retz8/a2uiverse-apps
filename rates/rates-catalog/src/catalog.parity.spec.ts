/** The catalog's two faces stay in lockstep: catalog.json ↔ the registry. */
import type {z} from 'zod';
import {SYSTEM_FUNCTIONS} from '@a2ui/web_core/v1_0';
import document from '../catalogs/v1.0/catalog.json';
import {CATALOG_ID} from './catalog-id';
import {COMPONENTS, FUNCTIONS} from './catalog.registry';

/** The functions a catalog document declares: every one but the protocol's own, such as `@index`. */
const SYSTEM = new Set(SYSTEM_FUNCTIONS.map(implementation => implementation.name));
const DECLARED = Object.keys(FUNCTIONS)
  .filter(name => !SYSTEM.has(name))
  .sort();

const schema = document as unknown as {
  $id: string;
  catalogId: string;
  components: Record<string, {properties: Record<string, unknown>; required?: string[]}>;
  functions: Record<string, {returnType: string; properties: {args: {properties: object}}}>;
  $defs: {anyComponent: {oneOf: {$ref: string}[]}; anyFunction: {oneOf: {$ref: string}[]}};
};

describe('catalog.json ↔ registry', () => {
  it('carries the catalog id in both identity fields', () => {
    expect(schema.$id).toBe(CATALOG_ID);
    expect(schema.catalogId).toBe(CATALOG_ID);
  });

  it('declares exactly the registry components, each in anyComponent', () => {
    expect(Object.keys(schema.components).sort()).toEqual(Object.keys(COMPONENTS).sort());
    const refs = schema.$defs.anyComponent.oneOf.map(entry =>
      entry.$ref.replace('#/components/', ''),
    );
    expect(refs.sort()).toEqual(Object.keys(COMPONENTS).sort());
  });

  it('declares exactly the registry functions, each in anyFunction', () => {
    expect(Object.keys(schema.functions).sort()).toEqual(DECLARED);
    const refs = schema.$defs.anyFunction.oneOf.map(entry =>
      entry.$ref.replace('#/functions/', ''),
    );
    expect(refs.sort()).toEqual(DECLARED);
  });

  it.each(Object.entries(COMPONENTS))('%s: its properties are its schema’s', (name, api) => {
    const declared = Object.keys(schema.components[name]!.properties).filter(
      key => key !== 'component',
    );
    const shape = (api.schema as z.ZodObject<z.ZodRawShape>).shape;
    expect(declared.sort()).toEqual(Object.keys(shape).sort());
  });

  it.each(Object.entries(COMPONENTS))('%s: what it requires its schema requires', (name, api) => {
    const required = (schema.components[name]!.required ?? []).filter(key => key !== 'component');
    const shape = (api.schema as z.ZodObject<z.ZodRawShape>).shape;
    const notOptional = Object.keys(shape).filter(key => !shape[key]!.isOptional());
    expect(required.sort()).toEqual(notOptional.sort());
  });

  it('declares convertAmount over an amount and a rate, returning a number', () => {
    const convert = schema.functions['convertAmount']!;
    expect(convert.returnType).toBe('number');
    expect(Object.keys(convert.properties.args.properties).sort()).toEqual(['amount', 'rate']);
  });
});
