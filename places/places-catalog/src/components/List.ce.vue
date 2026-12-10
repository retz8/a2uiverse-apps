<!-- A list of rows: one child repeated for each entry of an array, a hairline between rows. -->
<script setup lang="ts">
import type {PropType} from 'vue';
import type {ComponentNode} from '@a2ui/web_core/v1_0';
import {childrenOf, useChildElements, useNode} from '../glue';

defineOptions({inheritAttrs: false});
const props = defineProps({node: {type: Object as PropType<ComponentNode>, default: undefined}});

const resolved = useNode(() => props.node);
useChildElements(() => childrenOf(resolved.value['children']), 'listitem');
</script>

<template>
  <div class="list" role="list"><slot /></div>
</template>

<style>
:host {
  display: block;
  color-scheme: light dark;
  --rule: light-dark(#e3dfd7, #3a3733);
}
.list {
  display: flex;
  flex-direction: column;
}
::slotted(*) {
  padding-block: 0.875rem;
}
::slotted(:first-child) {
  padding-top: 0;
}
::slotted(:not(:first-child)) {
  border-top: 1px solid var(--rule);
}
</style>
