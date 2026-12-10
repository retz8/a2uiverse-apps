<!-- Words that open a page in a new tab: a name in the serif, or a quiet line in small type. -->
<script setup lang="ts">
import {computed, type PropType} from 'vue';
import type {ComponentNode} from '@a2ui/web_core/v1_0';
import {textOf, useHiddenWhenEmpty, useNode} from '../glue';

defineOptions({inheritAttrs: false});
const props = defineProps({node: {type: Object as PropType<ComponentNode>, default: undefined}});

const resolved = useNode(() => props.node);
const text = computed(() => textOf(resolved.value['text']));
const url = computed(() => {
  const address = textOf(resolved.value['url']);
  return /^https?:\/\//i.test(address) ? address : '';
});
const variant = computed(() => String(resolved.value['variant'] ?? 'name'));
useHiddenWhenEmpty(() => !text.value);
</script>

<template>
  <a
    v-if="text && url"
    class="link"
    :class="variant"
    :href="url"
    target="_blank"
    rel="noopener noreferrer"
    >{{ text }}</a
  >
  <span v-else-if="text" class="link" :class="variant">{{ text }}</span>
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
.link {
  color: var(--ink);
  text-decoration: none;
  overflow-wrap: anywhere;
}
a.link:hover {
  text-decoration: underline;
  text-underline-offset: 0.15em;
}
a.link:focus-visible {
  outline: 2px solid var(--ink);
  outline-offset: 2px;
  border-radius: 2px;
}
.name {
  font:
    600 1.0625rem/1.35 ui-serif,
    Georgia,
    'Times New Roman',
    serif;
}
.quiet {
  font:
    0.75rem/1.4 system-ui,
    sans-serif;
  color: var(--quiet);
}
</style>
