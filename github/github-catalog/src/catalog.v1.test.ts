/**
 * The document on A2UI v1.0 (task-21.18 decisions 1, 2 and 15): it loads at `1.0` with no name the
 * identifier rule refuses, and the seven icon-only controls keep `accessibility` as a required
 * property of their own, which a v1.0 surface passes them under its bare key.
 */
import {readFileSync} from 'node:fs';
import {describe, expect, it} from 'vitest';
import {Catalog, isValidUax31Identifier, MessageProcessor} from '@a2ui/web_core/v1_0';
import {CATALOG} from './catalog.js';

type Json = Record<string, unknown>;

// Path from the package root (vitest's cwd); import.meta.url is http-scheme under jsdom.
const document = JSON.parse(readFileSync('catalogs/v1.0/catalog.json', 'utf8')) as {
  protocolVersion: string;
  components: Record<string, {properties: Json; required: string[]}>;
};

describe('the document', () => {
  it('loads at 1.0', () => {
    expect(document.protocolVersion).toBe('1.0');
    expect(() => Catalog.fromJson(document, '1.0')).not.toThrow();
  });

  it('names every component and property as the identifier rule has them', () => {
    for (const [name, component] of Object.entries(document.components)) {
      expect(isValidUax31Identifier(name), name).toBe(true);
      for (const key of Object.keys(component.properties))
        expect(isValidUax31Identifier(key), `${name}.${key}`).toBe(true);
    }
  });

  it('spells the compound children without a dot', () => {
    expect(document.components).toHaveProperty('ActionListItem');
    expect(document.components).toHaveProperty('PageHeaderTitleArea');
    expect(document.components).not.toHaveProperty(['ActionList.Item']);
  });

  it('spells the aria properties in camelCase', () => {
    expect(Object.keys(document.components.NavList!.properties)).toEqual(
      expect.arrayContaining(['ariaLabel', 'ariaLabelledBy']),
    );
    expect(document.components.NavListItem!.properties).toHaveProperty('ariaCurrent');
    expect(document.components.UnderlineNav!.required).toContain('ariaLabel');
    expect(document.components.RadioGroup!.properties).toHaveProperty('ariaLabelledBy');
  });
});

const action = {event: {name: 'go'}};
const glyph = {id: 'glyph', component: 'Icon', name: 'kebab-horizontal'};

/** Each icon-only control as the root of a surface, every prop it requires but its label. */
const CONTROLS: Record<string, {props: Json; leaves: Json[]}> = {
  ActionBar: {
    props: {children: ['button']},
    leaves: [
      {
        id: 'button',
        component: 'ActionBarIconButton',
        icon: 'glyph',
        action,
        accessibility: {label: 'Bold'},
      },
      glyph,
    ],
  },
  ActionBarIconButton: {props: {icon: 'glyph', action}, leaves: [glyph]},
  ActionBarMenu: {props: {icon: 'glyph', items: [{label: 'Archive', action}]}, leaves: [glyph]},
  IconButton: {props: {icon: 'glyph', action}, leaves: [glyph]},
  ToggleSwitch: {props: {checked: false}, leaves: []},
  SegmentedControlIconButton: {props: {icon: 'glyph'}, leaves: [glyph]},
  NavListTrailingAction: {props: {icon: 'glyph', action}, leaves: [glyph]},
};

function paint(root: Json, leaves: Json[]): () => void {
  const processor = new MessageProcessor([CATALOG]);
  return () =>
    processor.processMessages([
      {version: '1.0', createSurface: {surfaceId: 's', catalogId: CATALOG.id}},
      {version: '1.0', updateComponents: {surfaceId: 's', components: [root, ...leaves]}},
    ] as never);
}

describe.each(Object.entries(CONTROLS))('%s', (name, {props, leaves}) => {
  it('requires accessibility in the document', () => {
    expect(document.components[name]!.required).toContain('accessibility');
  });

  it('is refused on a v1.0 surface without it', () => {
    expect(paint({id: 'root', component: name, ...props}, leaves)).toThrow(/accessibility/);
  });

  it('is accepted on a v1.0 surface with it, under its bare key', () => {
    const root = {id: 'root', component: name, ...props, accessibility: {label: 'More'}};
    expect(paint(root, leaves)).not.toThrow();
  });
});
