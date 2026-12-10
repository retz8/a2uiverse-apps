<!-- A summary line that opens its children in place, with no request. -->
<script lang="ts">
  import type {ComponentNode} from '@a2ui/web_core/v1_0';
  import {childElements, childrenOf, nodeProps, textOf} from '../glue.svelte';

  let {node}: {node?: ComponentNode} = $props();

  const resolved = nodeProps(() => node);
  childElements($host(), () => childrenOf(resolved.current['children']));

  const summary = $derived(textOf(resolved.current['summary']));
</script>

<details class="disclosure">
  <summary>{summary}</summary>
  <div class="body">
    <slot />
  </div>
</details>

<style>
  :host {
    display: block;
    color-scheme: light dark;
    --quiet: light-dark(#6b645c, #a39b92);
    --red: light-dark(#b3261e, #f2786d);
  }
  summary {
    cursor: pointer;
    font:
      0.875rem/1.4 system-ui,
      sans-serif;
    color: var(--quiet);
    width: fit-content;
  }
  summary::marker {
    color: var(--red);
  }
  summary:focus-visible {
    outline: 2px solid var(--red);
    outline-offset: 2px;
    border-radius: 2px;
  }
  .body {
    padding-top: 0.75rem;
  }
</style>
