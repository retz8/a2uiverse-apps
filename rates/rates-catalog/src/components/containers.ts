/** The three containers: `Card`, `Stack` and `List`. Each draws its children by their own tags. */
import {ChangeDetectionStrategy, Component, computed} from '@angular/core';
import {z} from 'zod';
import {ChildListSchema, DynamicStringSchema} from '@a2ui/web_core/v1_0';
import {HlmCardImports} from '@spartan-ng/helm/card';
import {ChildElements, childrenOf, FlorinElement, textOf} from '../glue';

export const CardApi = {
  name: 'Card',
  schema: z.object({
    title: DynamicStringSchema.optional(),
    description: DynamicStringSchema.optional(),
    children: ChildListSchema,
  }),
};

@Component({
  selector: 'florin-card',
  imports: [HlmCardImports, ChildElements],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {class: 'block'},
  template: `
    <section hlmCard>
      @if (title() || description()) {
        <header hlmCardHeader>
          @if (title()) {
            <h2 hlmCardTitle>{{ title() }}</h2>
          }
          @if (description()) {
            <p hlmCardDescription>{{ description() }}</p>
          }
        </header>
      }
      <div hlmCardContent class="flex flex-col gap-4" [florinChildren]="children()"></div>
    </section>
  `,
})
export class CardComponent extends FlorinElement {
  protected readonly title = computed(() => textOf(this.props()['title']));
  protected readonly description = computed(() => textOf(this.props()['description']));
  protected readonly children = computed(() => childrenOf(this.props()['children']));
}

export const StackApi = {
  name: 'Stack',
  schema: z.object({
    children: ChildListSchema,
    direction: z.enum(['vertical', 'horizontal']).optional(),
    align: z.enum(['start', 'center', 'end', 'stretch']).optional(),
  }),
};

const ALIGN = {
  start: 'items-start',
  center: 'items-center',
  end: 'items-end',
  stretch: 'items-stretch',
} as const;

@Component({
  selector: 'florin-stack',
  imports: [ChildElements],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {class: 'block'},
  template: `<div [class]="layout()" [florinChildren]="children()"></div>`,
})
export class StackComponent extends FlorinElement {
  protected readonly children = computed(() => childrenOf(this.props()['children']));
  protected readonly layout = computed(() => {
    const props = this.props();
    const horizontal = props['direction'] === 'horizontal';
    const named = props['align'] as keyof typeof ALIGN | undefined;
    const align = named ? ALIGN[named] : horizontal ? ALIGN.center : ALIGN.stretch;
    return `flex gap-3 ${horizontal ? 'flex-row flex-wrap' : 'flex-col'} ${align}`;
  });
}

export const ListApi = {
  name: 'List',
  schema: z.object({children: ChildListSchema}),
};

@Component({
  selector: 'florin-list',
  imports: [ChildElements],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {class: 'block'},
  template: `
    <div role="list" class="flex flex-col" [florinChildren]="children()" childRole="listitem"></div>
  `,
})
export class ListComponent extends FlorinElement {
  protected readonly children = computed(() => childrenOf(this.props()['children']));
}
