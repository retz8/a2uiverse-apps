<!-- Lays its children out in a column, or in a row whose last child takes the room left. -->
<script setup lang="ts">
import {computed, type PropType} from 'vue';
import type {ComponentNode} from '@a2ui/web_core/v1_0';
import {childrenOf, useChildElements, useNode} from '../glue';

defineOptions({inheritAttrs: false});
const props = defineProps({node: {type: Object as PropType<ComponentNode>, default: undefined}});

const resolved = useNode(() => props.node);
useChildElements(() => childrenOf(resolved.value['children']));

const row = computed(() => resolved.value['direction'] === 'horizontal');
const align = computed(() => String(resolved.value['align'] ?? (row.value ? 'center' : 'stretch')));
const gap = computed(() => String(resolved.value['gap'] ?? 'medium'));
</script>

<template>
  <div class="stack" :class="{row}" :data-align="align" :data-gap="gap"><slot /></div>
</template>

<style>
:host {
  display: block;
}
:host([hidden]) {
  display: none;
}
.stack {
  display: flex;
  flex-direction: column;
}
.row {
  flex-direction: row;
}
.row ::slotted(*) {
  min-width: 0;
}
.row ::slotted(:last-child) {
  flex: 1 1 auto;
}
[data-gap='small'] {
  gap: 0.25rem;
}
[data-gap='medium'] {
  gap: 1rem;
}
[data-gap='large'] {
  gap: 1.5rem;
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
[data-align='stretch'] {
  align-items: stretch;
}
</style>
