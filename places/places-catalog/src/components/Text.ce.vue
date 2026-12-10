<!-- A run of text, drawn only when it holds some: a heading in the serif, body text, or quiet text. -->
<script setup lang="ts">
import {computed, type PropType} from 'vue';
import type {ComponentNode} from '@a2ui/web_core/v1_0';
import {textOf, useHiddenWhenEmpty, useNode} from '../glue';

defineOptions({inheritAttrs: false});
const props = defineProps({node: {type: Object as PropType<ComponentNode>, default: undefined}});

const resolved = useNode(() => props.node);
const text = computed(() => textOf(resolved.value['text']));
const variant = computed(() => String(resolved.value['variant'] ?? 'body'));
useHiddenWhenEmpty(() => !text.value);
</script>

<template>
  <h2 v-if="text && variant === 'heading'" class="text heading">{{ text }}</h2>
  <p v-else-if="text" class="text" :class="{quiet: variant === 'quiet'}">{{ text }}</p>
</template>

<style>
:host {
  display: block;
  color-scheme: light dark;
  --ink: light-dark(#1c1b19, #ebe8e2);
  --quiet: light-dark(#6b665e, #a29d94);
}
:host([hidden]) {
  display: none;
}
.text {
  margin: 0;
  font:
    0.875rem/1.45 system-ui,
    sans-serif;
  color: var(--ink);
}
.heading {
  font-family: ui-serif, Georgia, 'Times New Roman', serif;
  font-size: 1.75rem;
  font-weight: 600;
  line-height: 1.2;
}
.quiet {
  color: var(--quiet);
  font-size: 0.9375rem;
}
</style>
