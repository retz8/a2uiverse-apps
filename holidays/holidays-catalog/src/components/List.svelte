<!-- A list of rows: one child repeated for each entry of an array in the data model. -->
<script lang="ts">
  import type {ComponentNode} from '@a2ui/web_core/v1_0';
  import {childElements, childrenOf, nodeProps} from '../glue.svelte';

  let {node}: {node?: ComponentNode} = $props();

  const resolved = nodeProps(() => node);
  childElements($host(), () => childrenOf(resolved.current['children']), 'listitem');
</script>

<div class="list" role="list">
  <slot />
</div>

<style>
  :host {
    display: block;
  }
  .list {
    display: flex;
    flex-direction: column;
  }
</style>
