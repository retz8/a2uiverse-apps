<!-- A small square picture, cropped to fill; drawn only when it has an address. -->
<script setup lang="ts">
import {computed, type PropType} from 'vue';
import type {ComponentNode} from '@a2ui/web_core/v1_0';
import {textOf, useHiddenWhenEmpty, useNode} from '../glue';

defineOptions({inheritAttrs: false});
const props = defineProps({node: {type: Object as PropType<ComponentNode>, default: undefined}});

const resolved = useNode(() => props.node);
const url = computed(() => {
  const address = textOf(resolved.value['url']);
  return /^https?:\/\//i.test(address) ? address : '';
});
const description = computed(() => textOf(resolved.value['description']));
useHiddenWhenEmpty(() => !url.value);
</script>

<template>
  <img v-if="url" class="image" :src="url" :alt="description" loading="lazy" decoding="async" />
</template>

<style>
:host {
  display: block;
  flex: none;
  color-scheme: light dark;
  --rule: light-dark(#e3dfd7, #3a3733);
}
:host([hidden]) {
  display: none;
}
.image {
  display: block;
  width: 4.5rem;
  height: 4.5rem;
  object-fit: cover;
  border-radius: 2px;
  background: var(--rule);
}
</style>
