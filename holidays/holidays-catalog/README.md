# holidays-catalog

An A2UI catalog for [Redletter](../README.md): six components made as custom elements in [Svelte](https://svelte.dev/), each drawing in its own shadow root, for A2UI **v1.0**.

The catalog holds no React code and exports no `Provider`. Each component is a Svelte component compiled to a custom element with Svelte's `customElement` compiler option, and it implements upstream A2UI's contract for a universal component itself: the host gives the element its `node`, and the element binds from it.

## Using it

```js
import {CATALOG, CATALOG_ID} from 'holidays-catalog';
```

- **`CATALOG`**: every component and function. Each component's entry carries its element class, the one Svelte's compiler makes, and the tag it gives; the catalog defines no element, and the host defines each.
- **`CATALOG_ID`**: the catalog's id. A surface created with it renders with this catalog.

## Components

The containers are `Stack`, which lays its children out in a column or a row, `List`, which repeats one child for each row of data, and `Disclosure`, a summary line that opens its children in place. The leaves are `Text`, `Select`, which sends a press when its choice changes, and `Item`, a row holding a leading mark, a title and an optional quiet note. Each is described in `catalogs/v1.0/catalog.json`.

A container's children are its own children in the light DOM, shown through a `<slot>` in its shadow root. The catalog carries the basic functions the host lends, and none of its own.

## Look

A printed calendar page: the system's own typeface, ink on the page's own background, one red accent on each row's date, a quieter ink for a region line and the year's count, a hairline between rows, no card and no shadow. Each element's styles are in its own shadow root, written with `light-dark()` under `color-scheme: light dark`, so light and dark follow the operating system's setting with nothing marked. The catalog ships no stylesheet, no typeface and no icons.

## Files

| File                         | What it is                                                                    |
| ---------------------------- | ----------------------------------------------------------------------------- |
| `catalogs/v1.0/catalog.json` | the catalog document the agent reads                                          |
| `src/index.ts`               | the package's entry: `CATALOG` and `CATALOG_ID`                               |
| `src/catalog.ts`             | each entry: its Api, its tag, its element                                     |
| `src/glue.svelte.ts`         | binding from `node`, and a container's children made by their entries' tags   |
| `src/components/`            | the six components, and `apis.ts`, their schemas                              |
| `svelte.config.js`           | the custom element compiler option                                            |
| `vite.config.ts`             | the library build: one entry, the two packages the host lends left as imports |

## Build and test

From this folder:

```bash
pnpm build        # vite build, into dist/index.js
pnpm typecheck    # svelte-check
pnpm test         # vitest, on jsdom
pnpm check
```

`check` packs the built package with Stellify in memory and runs the gate A2UIVerse runs when it installs the app; it writes nothing. The tests hold `catalog.json` to the components and functions, and draw the agent's example screens through the real A2UI runtime: the year opened, a country chosen, and the answer taken in place.

## Connecting to A2UIVerse

[A2UIVerse](https://github.com/retz8/a2uiverse) compiles no catalog in. Its pack tool, [Stellify](https://github.com/retz8/a2uiverse/tree/main/packages/stellify), this package's one dev dependency on the platform, bundles `dist/index.js` into a catalog artifact, and the app is installed with it. A2UIVerse's client loads the artifact at runtime, defines each element under a tag of that build's own, and draws every surface in this catalog with `CATALOG`. The same dependency publishes the app to A2UIVerse's marketplace from this folder, `pnpm exec stellify publish <app-id> <card-url> dist/artifact` after `pnpm exec stellify pack`, as [Stellify's README](https://github.com/retz8/a2uiverse/tree/main/packages/stellify) walks through.
