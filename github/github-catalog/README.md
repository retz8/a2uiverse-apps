# github-catalog

An A2UI catalog for GitHub, built on [Primer](https://primer.style/), GitHub's real design system. It targets A2UI **v1.0** on top of [`@a2ui/react`](https://www.npmjs.com/package/@a2ui/react).

It is a custom catalog, as Gmail's, Calendar's, CircleCI's and Linear's are; only the two mock stores theme the basic A2UI catalog. This one maps every component onto Primer.

## What's in it

**146 components and 19 renderer-side functions.** The components cover text and labels, buttons and toolbars, form controls, lists and menus, containers, navigation, page layouts and overlays, each with its compound children (`ActionListItem`, `PageHeaderTitle`, …). The functions are local effects, validations, formatting and boolean logic that run without a round trip to the agent.

A2UI v1.0 names components and properties as identifiers, so a Primer compound child loses its dot (`ActionList.Item` is `ActionListItem`) and a Primer `aria-*` prop is camelCase (`aria-label` is `ariaLabel`). The icon-only controls require `accessibility`, a property of their own, written under that bare key.

The full list is [`catalogs/v1.0/catalog.json`](catalogs/v1.0/catalog.json).

## Two halves of one contract

- **`catalogs/v1.0/catalog.json`**: the catalog document. It describes every component and function to the model. The agent reads it to build its prompt and to validate what it paints.
- **`src/`**: the React implementation. For each component, a zod schema and a Primer render, assembled into `CATALOG`.

## Using it

```ts
import {CATALOG, CATALOG_ID, Provider} from 'github-catalog';
```

- **`CATALOG`**: every component and function, ready for an A2UI `MessageProcessor`.
- **`CATALOG_ID`**: the catalog's id. A surface created with it renders with this catalog.
- **`Provider`**: Primer's theme and styles. Wrap each surface rendered with this catalog in it; nothing else needs setting up.

The Provider keeps Primer inside its own wrapper. Its tokens are scoped to that wrapper rather than the page, and Primer's overlays open inside it, so they stay themed and never land on top of anything else on the page. `ConfirmationDialog` is drawn in place in the view rather than over it, and takes focus only while nothing else on the page holds it. Light or dark follows the OS. A page layout follows the width of the fragment it is drawn in, not the window's: below Primer's breakpoint, 48rem, it takes Primer's narrow layout, its regions stacked.

The package ships Primer itself at exact versions. The host supplies only what must be shared: React, `@a2ui/react` / `@a2ui/web_core`, and zod.

## Build and test

```bash
pnpm --filter github-catalog build
pnpm --filter github-catalog typecheck
pnpm --filter github-catalog test
pnpm --filter github-catalog check
```

`check` packs the built package with Stellify in memory and runs the gate A2UIVerse runs when it installs the app; it writes nothing.

Two tests keep the halves in step: **parity** checks that every zod schema matches its `catalog.json` entry, and **exact set** checks that `CATALOG` holds exactly the registered components and functions. Each component also has its own schema and render tests beside it. A sheet test checks that every Primer class `primer-children.css` and `primer-narrow.css` name is one Primer's own stylesheets declare, and that the narrow page layout sits at Primer's breakpoint.

## Layout

```
catalogs/v1.0/catalog.json     the catalog document
src/
  catalog.ts                   assembles CATALOG
  catalog.registry.ts          the list of components and functions the tests walk
  components/<name>/           <name>.schema.ts (zod) and <name>.tsx (Primer render), with tests
  functions/                   one file per renderer-side function, with tests
  shared/                      helpers shared across components
  primer-children.css          Primer's rules between a parent and its children, restated for children that are components of their own
  primer-narrow.css            Primer's narrow page layout, keyed to the fragment's width
```

## Adding a component

Two repo skills in `.claude/skills/`: `design-catalog-component` settles the design with you and writes a decision doc; `build-catalog-component` then builds it: the `catalog.json` entry, the schema, the render, and the agent's fixture.

## Connecting to A2UIVerse

[A2UIVerse](https://github.com/retz8/a2uiverse) compiles no catalog in. Its pack tool, [Stellify](https://github.com/retz8/a2uiverse/tree/main/packages/stellify), this package's one dev dependency on the platform, packs the built package into a catalog artifact, and the app is installed with it. A2UIVerse's client loads the artifact at runtime and renders every surface in this catalog with `CATALOG`, inside `Provider`. A2UIVerse puts several apps' catalogs on one page, so its collision detector flags a catalog whose styles escape its wrapper. The same dependency publishes the app to A2UIVerse's marketplace from this folder — `pnpm exec stellify publish <app-id> <card-url> dist/artifact`, after `pnpm exec stellify pack` — as [Stellify's README](https://github.com/retz8/a2uiverse/tree/main/packages/stellify) walks through.
