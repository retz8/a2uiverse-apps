/// <reference types="vitest/config" />
import {svelte} from '@sveltejs/vite-plugin-svelte';
import {defineConfig} from 'vite';

// The catalog is built as a library: one entry, Svelte's runtime inside it, and the two packages
// the host lends left as imports. Each component's styles are inlined into its element's shadow
// root, so the build writes no stylesheet.
export default defineConfig({
  plugins: [svelte()],
  build: {
    lib: {entry: 'src/index.ts', formats: ['es'], fileName: 'index'},
    rolldownOptions: {external: [/^@a2ui\/web_core(\/|$)/, 'zod']},
  },
  resolve: process.env.VITEST ? {conditions: ['browser']} : undefined,
  test: {environment: 'jsdom', include: ['src/**/*.test.ts']},
});
