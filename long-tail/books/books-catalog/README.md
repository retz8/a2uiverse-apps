# books-catalog

An A2UI catalog for [Shelfmark](../README.md): the basic A2UI catalog, unchanged, in Shelfmark's printed-page look.

The catalog adds no components of its own. `CATALOG` reuses the components and functions of `@a2ui/web_core`'s basic catalog as they are, and the look comes entirely from the `Provider`.

## Using it

```ts
import {CATALOG, CATALOG_ID, Provider} from 'books-catalog';
```

- **`CATALOG`**: the basic components and functions, ready for an A2UI `MessageProcessor`.
- **`CATALOG_ID`**: the catalog's id. A surface created with it renders with this catalog.
- **`Provider`**: Shelfmark's theme. Wrap each surface rendered with this catalog in it; nothing else needs setting up.

## Theme

The Provider sets its design tokens and a small stylesheet on its own wrapper element, never on the page, so the theme stays inside the wrapper. Light or dark follows the OS.

The theme is a printed page: a serif already on the person's machine for headings and text, so nothing is downloaded; ink-dark text on a warm paper tone; and one deep oxblood accent, on the primary colour and on the secondary ones a default button draws in. The tokens are in `src/provider.tsx`. `src/theme.css` holds only what no token reaches: a caption at its row's size and upright, a heading, written with Markdown's `#` marks, with the browser's own space above and below it, and a button's text in the page's serif, a borderless button's read from the start.

When the basic components can't show something Shelfmark needs, such as a status coloured per row, add a component of your own beside them.

## Files

| File                         | What it is                                                                      |
| ---------------------------- | ------------------------------------------------------------------------------- |
| `catalogs/v1.0/catalog.json` | the upstream v1 basic catalog, with only its ids, title and description changed |
| `src/catalog.ts`             | the runtime catalog: the basic components and functions                         |
| `src/provider.tsx`           | the tokens, light and dark                                                      |
| `src/theme.css`              | the stylesheet, scoped to the Provider's wrapper: what no token reaches         |

## Build and test

From this folder:

```bash
pnpm build
pnpm test
pnpm check
```

`check` packs the built package with Stellify in memory and runs the gate A2UIVerse runs when it installs the app; it writes nothing.

**Keeping up with upstream.** `catalog.json` is a copy of the v1 basic catalog document the pinned `@a2ui/web_core` ships. A test compares its `components`, `functions` and `$defs` with that document whole, so bumping that version past an upstream change turns the build red. To fix it, copy the three blocks again; the document's own fields (`$id`, `catalogId`, `title`, `description`, `protocolVersion`) stay as they are.

## Connecting to A2UIVerse

[A2UIVerse](https://github.com/retz8/a2uiverse) compiles no catalog in. Its pack tool, [Stellify](https://github.com/retz8/a2uiverse/tree/main/packages/stellify), this package's one dev dependency on the platform, packs the built package into a catalog artifact, and the app is installed with it. A2UIVerse's client loads the artifact at runtime and renders every surface in this catalog with `CATALOG`, inside `Provider`. A2UIVerse puts several apps' catalogs on one page, so its collision detector flags a catalog whose styles escape its wrapper. The same dependency publishes the app to A2UIVerse's marketplace from this folder — `pnpm exec stellify publish <app-id> <card-url> dist/artifact`, after `pnpm exec stellify pack` — as [Stellify's README](https://github.com/retz8/a2uiverse/tree/main/packages/stellify) walks through. A publisher who runs A2UIVerse can publish from its Publish page instead, with the `dist/artifact` folder `pack` wrote and, for a card that asks sign-in, the file `stellify preview` captured; `pack` and `preview` stay on the terminal.
