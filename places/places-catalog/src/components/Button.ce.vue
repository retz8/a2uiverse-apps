<!-- A button that sends its action when pressed; drawn only when it has a label. -->
<script setup lang="ts">
import {computed, type PropType} from 'vue';
import type {ComponentNode} from '@a2ui/web_core/v1_0';
import {actionOf, textOf, useHiddenWhenEmpty, useNode} from '../glue';

defineOptions({inheritAttrs: false});
const props = defineProps({node: {type: Object as PropType<ComponentNode>, default: undefined}});

const resolved = useNode(() => props.node);
const label = computed(() => textOf(resolved.value['label']));
useHiddenWhenEmpty(() => !label.value);

function press(): void {
  void actionOf(resolved.value['action'])?.();
}
</script>

<template>
  <button v-if="label" class="button" type="button" @click="press">{{ label }}</button>
</template>

<style>
:host {
  display: block;
  color-scheme: light dark;
  --ink: light-dark(#1c1b19, #ebe8e2);
  --rule: light-dark(#d2cdc3, #4a4640);
}
:host([hidden]) {
  display: none;
}
.button {
  font:
    0.875rem/1.4 system-ui,
    sans-serif;
  color: var(--ink);
  background: transparent;
  border: 1px solid var(--rule);
  border-radius: 2px;
  padding: 0.375rem 0.875rem;
  cursor: pointer;
}
.button:hover {
  border-color: var(--ink);
}
.button:focus-visible {
  outline: 2px solid var(--ink);
  outline-offset: 2px;
}
</style>
