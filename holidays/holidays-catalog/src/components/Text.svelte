<!-- A run of text, drawn only when it holds some. -->
<script lang="ts">
  import type {ComponentNode} from '@a2ui/web_core/v1_0';
  import {nodeProps, textOf} from '../glue.svelte';

  let {node}: {node?: ComponentNode} = $props();

  const resolved = nodeProps(() => node);
  const text = $derived(textOf(resolved.current['text']));
  const variant = $derived(String(resolved.current['variant'] ?? 'body'));
</script>

{#if text}
  {#if variant === 'heading'}
    <h2 class="text heading">{text}</h2>
  {:else}
    <p class="text" class:quiet={variant === 'quiet'}>{text}</p>
  {/if}
{/if}

<style>
  :host {
    display: block;
    color-scheme: light dark;
    --ink: light-dark(#1f1c19, #ece7e1);
    --quiet: light-dark(#6b645c, #a39b92);
  }
  .text {
    margin: 0;
    font:
      0.9375rem/1.45 system-ui,
      sans-serif;
    color: var(--ink);
  }
  .heading {
    font-size: 1.125rem;
    font-weight: 600;
    line-height: 1.3;
  }
  .quiet {
    color: var(--quiet);
    font-size: 0.875rem;
  }
</style>
