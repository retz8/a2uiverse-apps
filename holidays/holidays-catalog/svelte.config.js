/** @type {import("@sveltejs/vite-plugin-svelte").SvelteConfig} */
export default {
  // Every component is compiled to a custom element. No component names a tag: Svelte defines
  // nothing, and each element class rides on its component as `element`.
  compilerOptions: {customElement: true},
};
