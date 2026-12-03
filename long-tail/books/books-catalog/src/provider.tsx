/**
 * The catalog's Provider: Shelfmark's printed-page theme, written only on the Provider's own
 * wrapper — never `:root`, no global stylesheet — so composition with other catalogs stays
 * collision-free. This is the bundle's one Provider and one CSS setup.
 *
 * A printed page: a serif already on the person's machine for headings and text, ink-dark text
 * on a warm paper tone, and one deep accent, on the primary colour and on the secondary ones a
 * default button draws in. The bundle loads no font.
 */
import {useEffect, useState, type CSSProperties, type ReactNode} from 'react';

const DARK = '(prefers-color-scheme: dark)';

/** Follow the OS appearance, from the same media query a host canvas reads. */
function useSystemAppearance(): 'light' | 'dark' {
  const [appearance, setAppearance] = useState<'light' | 'dark'>(() =>
    typeof window !== 'undefined' && window.matchMedia?.(DARK).matches ? 'dark' : 'light',
  );
  useEffect(() => {
    const query = window.matchMedia?.(DARK);
    if (!query) return;
    const onChange = () => setAppearance(query.matches ? 'dark' : 'light');
    query.addEventListener('change', onChange);
    return () => query.removeEventListener('change', onChange);
  }, []);
  return appearance;
}

/** A book serif on each platform: Iowan Old Style and Palatino on macOS, Palatino Linotype and
 * Book Antiqua on Windows, Georgia almost everywhere, then the system's own serif. */
const FONT_STACK =
  "'Iowan Old Style', 'Palatino Linotype', Palatino, 'Book Antiqua', Georgia, Cambria, serif";

let themeLoaded: Promise<unknown> | null = null;

/** The product sheet, scoped to the wrapper class; loaded on first mount, nothing global. */
function loadTheme() {
  themeLoaded ??= import('./theme.css');
  return themeLoaded;
}

/** Shape, type and spacing — appearance-independent. */
const STRUCTURE = {
  '--a2ui-border-radius': '4px',
  '--a2ui-font-family-title': FONT_STACK,
  '--a2ui-font-size-xs': '0.6875rem',
  '--a2ui-font-size-s': '0.75rem',
  '--a2ui-font-size-m': '0.9375rem',
  // An `h3` at the size it has always drawn: the browser's own heading, 1.17 times the body.
  '--a2ui-font-size-l': '1.17rem',
  '--a2ui-font-size-xl': '1.375rem',
  '--a2ui-font-size-2xl': '1.75rem',
  '--a2ui-line-height-body': '1.55',
  '--a2ui-line-height-headings': '1.25',
  '--a2ui-spacing-xs': '0.25rem',
  '--a2ui-spacing-s': '0.5rem',
  '--a2ui-spacing-m': '0.75rem',
  '--a2ui-spacing-l': '1.25rem',
  // A list flush with what is above it, as it has always drawn.
  '--a2ui-list-padding': '0',
  '--a2ui-button-border-radius': '4px',
  '--a2ui-card-border-radius': '6px',
  '--a2ui-textfield-border-radius': '4px',
  '--a2ui-choicepicker-chip-border-radius': '4px',
} as const;

/** Light appearance: ink on warm paper, an oxblood accent. */
const LIGHT = {
  '--a2ui-color-background': '#f7f1e3',
  '--a2ui-color-on-background': '#2b2520',
  '--a2ui-color-surface': '#fbf7ee',
  '--a2ui-color-on-surface': '#2b2520',
  '--a2ui-color-primary': '#7b2d26',
  '--a2ui-color-on-primary': '#fbf7ee',
  '--a2ui-color-secondary': '#f1e3dc',
  '--a2ui-color-on-secondary': '#7b2d26',
  '--a2ui-color-border': '#d9cdb6',
  '--a2ui-color-input': '#fffdf7',
  '--a2ui-color-on-input': '#2b2520',
  '--a2ui-card-box-shadow': '0 1px 2px 0 rgba(60, 40, 20, 0.18)',
  '--a2ui-text-caption-color': '#6b5f52',
} as const;

/** Dark appearance, on the same roles: pale ink on a dark brown page. */
const DARK_TOKENS = {
  '--a2ui-color-background': '#1d1915',
  '--a2ui-color-on-background': '#ece3d2',
  '--a2ui-color-surface': '#27221c',
  '--a2ui-color-on-surface': '#ece3d2',
  '--a2ui-color-primary': '#e0a093',
  '--a2ui-color-on-primary': '#2a1210',
  '--a2ui-color-secondary': '#3f2a25',
  '--a2ui-color-on-secondary': '#e0a093',
  '--a2ui-color-border': '#4a4036',
  '--a2ui-color-input': '#27221c',
  '--a2ui-color-on-input': '#ece3d2',
  '--a2ui-card-box-shadow': '0 1px 2px 0 rgba(0, 0, 0, 0.6)',
  '--a2ui-text-caption-color': '#b3a796',
} as const;

export const TOKENS = {...STRUCTURE, ...LIGHT} as const satisfies Record<
  `--a2ui-${string}`,
  string
>;

export const TOKENS_DARK = {...STRUCTURE, ...DARK_TOKENS} as const satisfies Record<
  `--a2ui-${string}`,
  string
>;

/**
 * Wraps every books-catalog surface. `display: contents` keeps the wrapper out of layout;
 * custom properties still cascade to the subtree.
 */
export function Provider({children}: {children: ReactNode}) {
  useEffect(() => {
    void loadTheme();
  }, []);
  const tokens = useSystemAppearance() === 'dark' ? TOKENS_DARK : TOKENS;
  return (
    <div
      className="books-catalog"
      style={{display: 'contents', fontFamily: FONT_STACK, ...tokens} as CSSProperties}
    >
      {children}
    </div>
  );
}
