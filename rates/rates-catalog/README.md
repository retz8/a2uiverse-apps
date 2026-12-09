# rates-catalog

An A2UI catalog for [Florin](../README.md): nine components made as custom elements in Angular, on [Spartan UI](https://www.spartan.ng/), for A2UI **v1.0**.

The catalog holds no React code and exports no `Provider`. Each component is an Angular component made into a custom element with `createCustomElement` of `@angular/elements`, and it implements upstream A2UI's contract for a universal component itself: the host gives the element its `node`, and the element binds from it.

## Using it

```js
import {CATALOG, CATALOG_ID} from 'rates-catalog';
```

- **`CATALOG`**: every component and function. Each component's entry carries its element class and the tag it gives; the catalog defines no element, and the host defines each.
- **`CATALOG_ID`**: the catalog's id. A surface created with it renders with this catalog.

Florin's one Angular application is made when the module loads.

## Components

The containers are `Card`, `Stack`, and `List`, which repeats one child for each row of data. The leaves are `Text`, `NumberField`, `Select`, `Button`, `Item`, a row holding a label and a value, and `Separator`. Each is described in `catalogs/v1.0/catalog.json`.

The catalog carries the basic functions the host lends and one of its own, `convertAmount`, an amount times a rate, which recomputes the converter's result in the page as an amount is typed.

## Look

Spartan UI as its tool generates it: the `nova` style and the `neutral` theme, light and dark. Each element marks itself with the class `florin`, and marks its frame, the element A2UIVerse draws Florin in, with `dark` while the operating system's setting is dark: A2UIVerse reads Spartan UI's `:root.dark` as that frame. Spartan UI's code is in `libs/ui/`, copied in by its tool and left as written.

The select's list opens right after its trigger, inside the fragment that holds it: Florin replaces the CDK's position builder so a connected overlay is inserted beside its trigger. It is still drawn on top of the page, as a native popover; a browser without the Popover API puts it under `document.body` instead, where Florin's styles do not reach.

## Files

| File                         | What it is                                                                  |
| ---------------------------- | --------------------------------------------------------------------------- |
| `catalogs/v1.0/catalog.json` | the catalog document the agent reads                                        |
| `src/main.ts`                | the application and `CATALOG`, the application builder's entry              |
| `src/catalog.ts`             | each entry: its Api, its tag, its element                                   |
| `src/glue.ts`                | binding from `node`, and a container's children made by their entries' tags |
| `src/components/`            | the nine components                                                         |
| `src/functions/`             | `convertAmount`                                                             |
| `src/overlay.ts`             | the CDK's position builder, its overlays inserted beside their triggers     |
| `src/styles.css`             | Tailwind and Spartan UI's theme, as its tool writes them                    |
| `index.js`                   | the package's entry: the built stylesheet, and the built entry              |

## Build and test

From this folder:

```bash
pnpm build        # ng build, into dist/browser
pnpm typecheck
pnpm test         # ng test, on Vitest
pnpm check
```

`check` packs the built package with Stellify in memory and runs the gate A2UIVerse runs when it installs the app; it writes nothing. The tests hold `catalog.json` to the components and functions, and draw the agent's example screens through the real A2UI runtime: typing an amount, Swap, and a currency chosen.

## Connecting to A2UIVerse

[A2UIVerse](https://github.com/retz8/a2uiverse) compiles no catalog in. Its pack tool, [Stellify](https://github.com/retz8/a2uiverse/tree/main/packages/stellify), this package's one dev dependency on the platform, bundles `index.js` into a catalog artifact, with the stylesheet it imports, and the app is installed with it. A2UIVerse's client loads the artifact at runtime, defines each element under a tag of that build's own, and draws every surface in this catalog with `CATALOG`. The same dependency publishes the app to A2UIVerse's marketplace from this folder, `pnpm exec stellify publish <app-id> <card-url> dist/artifact` after `pnpm exec stellify pack`, as [Stellify's README](https://github.com/retz8/a2uiverse/tree/main/packages/stellify) walks through.
