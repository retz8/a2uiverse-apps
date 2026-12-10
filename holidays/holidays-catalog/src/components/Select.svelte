<!-- A choice among options; choosing one writes it and sends the press. -->
<script lang="ts">
  import type {ComponentNode} from '@a2ui/web_core/v1_0';
  import {actionOf, nodeProps, textOf, valueOf, writerOf} from '../glue.svelte';

  let {node}: {node?: ComponentNode} = $props();

  interface Option {
    value: string;
    label: string;
  }

  function optionsOf(prop: unknown): Option[] {
    const value = valueOf(prop);
    if (!Array.isArray(value)) return [];
    return value.flatMap(entry => {
      if (!entry || typeof entry !== 'object') return [];
      const {value: optionValue, label} = entry as Record<string, unknown>;
      if (typeof optionValue !== 'string') return [];
      return [{value: optionValue, label: typeof label === 'string' ? label : optionValue}];
    });
  }

  const resolved = nodeProps(() => node);
  const label = $derived(textOf(resolved.current['label']));
  const value = $derived(textOf(resolved.current['value']));
  const options = $derived(optionsOf(resolved.current['options']));

  function chosen(event: Event & {currentTarget: HTMLSelectElement}): void {
    const next = event.currentTarget.value;
    if (next === value) return;
    writerOf<string>(resolved.current['value'])?.(next);
    void actionOf(resolved.current['action'])?.();
  }
</script>

<label class="select">
  <span class="label">{label}</span>
  <select onchange={chosen}>
    {#each options as option (option.value)}
      <option value={option.value} selected={option.value === value}>{option.label}</option>
    {/each}
  </select>
</label>

<style>
  :host {
    display: block;
    color-scheme: light dark;
    --ink: light-dark(#1f1c19, #ece7e1);
    --quiet: light-dark(#6b645c, #a39b92);
    --red: light-dark(#b3261e, #f2786d);
    --rule: light-dark(#e2dcd4, #3b3632);
  }
  .select {
    display: flex;
    flex-direction: column;
    gap: 0.25rem;
    font:
      0.9375rem/1.45 system-ui,
      sans-serif;
    color: var(--ink);
  }
  .label {
    color: var(--quiet);
    font-size: 0.8125rem;
  }
  select {
    font: inherit;
    color: inherit;
    background: transparent;
    border: 1px solid var(--rule);
    border-radius: 4px;
    padding: 0.25rem 0.5rem;
  }
  select:focus-visible {
    outline: 2px solid var(--red);
    outline-offset: 1px;
  }
</style>
