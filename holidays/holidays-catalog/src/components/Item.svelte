<!-- A row: a leading mark, a title, and an optional quiet note under it. -->
<script lang="ts">
  import type {ComponentNode} from '@a2ui/web_core/v1_0';
  import {nodeProps, textOf} from '../glue.svelte';

  let {node}: {node?: ComponentNode} = $props();

  const resolved = nodeProps(() => node);
  const mark = $derived(textOf(resolved.current['mark']));
  const title = $derived(textOf(resolved.current['title']));
  const note = $derived(textOf(resolved.current['note']));
</script>

<div class="item">
  <span class="mark">{mark}</span>
  <span class="body">
    <span class="title">{title}</span>
    {#if note}
      <span class="note">{note}</span>
    {/if}
  </span>
</div>

<style>
  :host {
    display: block;
    color-scheme: light dark;
    --ink: light-dark(#1f1c19, #ece7e1);
    --quiet: light-dark(#6b645c, #a39b92);
    --red: light-dark(#b3261e, #f2786d);
    --rule: light-dark(#e2dcd4, #3b3632);
  }
  :host(:not(:first-child)) .item {
    border-top: 1px solid var(--rule);
  }
  .item {
    display: grid;
    grid-template-columns: 6.5rem 1fr;
    gap: 1rem;
    padding: 0.625rem 0;
    font:
      0.9375rem/1.45 system-ui,
      sans-serif;
    color: var(--ink);
  }
  .mark {
    color: var(--red);
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
  .body {
    display: flex;
    flex-direction: column;
    gap: 0.125rem;
    min-width: 0;
  }
  .note {
    color: var(--quiet);
    font-size: 0.8125rem;
    overflow-wrap: anywhere;
  }
</style>
