<!-- Lays its children out in a column, or in a row that wraps. -->
<script lang="ts">
  import type {ComponentNode} from '@a2ui/web_core/v1_0';
  import {childElements, childrenOf, nodeProps} from '../glue.svelte';

  let {node}: {node?: ComponentNode} = $props();

  const resolved = nodeProps(() => node);
  childElements($host(), () => childrenOf(resolved.current['children']));

  const row = $derived(resolved.current['direction'] === 'horizontal');
  const align = $derived(String(resolved.current['align'] ?? (row ? 'end' : 'stretch')));
</script>

<div class="stack" class:row data-align={align}>
  <slot />
</div>

<style>
  :host {
    display: block;
  }
  .stack {
    display: flex;
    flex-direction: column;
    gap: 1rem;
  }
  .row {
    flex-direction: row;
    flex-wrap: wrap;
    column-gap: 1.25rem;
    row-gap: 0.5rem;
  }
  [data-align='start'] {
    align-items: flex-start;
  }
  [data-align='center'] {
    align-items: center;
  }
  [data-align='end'] {
    align-items: flex-end;
  }
  [data-align='baseline'] {
    align-items: baseline;
  }
  [data-align='stretch'] {
    align-items: stretch;
  }
</style>
