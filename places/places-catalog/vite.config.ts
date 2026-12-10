import vue from '@vitejs/plugin-vue';
import {defineConfig} from 'vite';

// The catalog is built as a library: one entry, Vue's runtime inside it, and the two packages the
// host lends left as imports. A component in a `.ce.vue` file is compiled in custom element mode,
// its styles inlined into its element's shadow root, so the build writes no stylesheet. Vite
// leaves `process.env.NODE_ENV` in a library build, and Vue's runtime reads it.
export default defineConfig(({mode}) => ({
  plugins: [vue()],
  define: {'process.env.NODE_ENV': JSON.stringify(mode)},
  build: {
    lib: {entry: 'src/index.ts', formats: ['es'], fileName: 'index'},
    rolldownOptions: {external: [/^@a2ui\/web_core(\/|$)/, 'zod']},
  },
}));
