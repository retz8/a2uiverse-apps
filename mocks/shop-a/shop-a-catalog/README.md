# shop-a-catalog

An A2UI catalog for Aperture & Co, an invented camera store: the basic A2UI catalog, unchanged, in a neutral theme with a warm-brown accent.

The catalog adds no components of its own. `CATALOG` reuses the components and functions of `@a2ui/web_core`'s basic catalog as they are, and the look comes entirely from the `Provider`.

## Using it

```ts
import {CATALOG, CATALOG_ID, Provider} from 'shop-a-catalog';
```

- **`CATALOG`**: the basic components and functions, ready for an A2UI `MessageProcessor`.
- **`CATALOG_ID`**: the catalog's id. A surface created with it renders with this catalog.
- **`Provider`**: the store's theme. Wrap each surface rendered with this catalog in it; nothing else needs setting up.

## Theme

The Provider sets its design tokens and a small stylesheet on its own wrapper element, never on the page, so the theme stays inside the wrapper. The palette is neutral except for the accent, warm brown here and teal in [`shop-b-catalog`](../../shop-b/shop-b-catalog/), so the two stores can be told apart side by side. The accent sits on the primary colour and on the secondary ones a default button draws in: its text the accent, its hover a tint of it. The stylesheet holds only what no token reaches: a caption at its row's size and upright, and a heading, written with Markdown's `#` marks, with the browser's own space above and below it. Everything else keeps the basic catalog's defaults.

Light or dark follows the OS.

## Files

| File                         | What it is                                                                      |
| ---------------------------- | ------------------------------------------------------------------------------- |
| `catalogs/v1.0/catalog.json` | the upstream v1 basic catalog, with only its ids, title and description changed |
| `src/catalog.ts`             | the runtime catalog: the basic components and functions                         |
| `src/provider.tsx`           | the tokens, light and dark                                                      |
| `src/theme.css`              | the stylesheet, scoped to the Provider's wrapper: what no token reaches         |

## Build and test

```bash
pnpm --filter shop-a-catalog build
pnpm --filter shop-a-catalog test
pnpm --filter shop-a-catalog check
```

`check` packs the built package with Stellify in memory and runs the gate A2UIVerse runs when it installs the app; it writes nothing.

**Keeping up with upstream.** `catalog.json` is a copy of the v1 basic catalog document the pinned `@a2ui/web_core` ships. A test compares its `components`, `functions` and `$defs` with that document whole, so bumping that version past an upstream change turns the build red. To fix it, copy the three blocks again; the document's own fields (`$id`, `catalogId`, `title`, `description`, `protocolVersion`) stay as they are.

## Connecting to A2UIVerse

[A2UIVerse](https://github.com/retz8/a2uiverse) compiles no catalog in. Its pack tool, [Stellify](https://github.com/retz8/a2uiverse/tree/main/packages/stellify), this package's one dev dependency on the platform, packs the built package into a catalog artifact, and the app is installed with it. A2UIVerse's client loads the artifact at runtime and renders every surface in this catalog with `CATALOG`, inside `Provider`. A2UIVerse puts several apps' catalogs on one page, so its collision detector flags a catalog whose styles escape its wrapper. The same dependency publishes the app to A2UIVerse's marketplace from this folder — `pnpm exec stellify publish <app-id> <card-url> dist/artifact`, after `pnpm exec stellify pack` — as [Stellify's README](https://github.com/retz8/a2uiverse/tree/main/packages/stellify) walks through.
