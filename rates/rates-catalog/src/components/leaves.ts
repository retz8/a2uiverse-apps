/** The leaves that show a value: `Text`, `Item` and `Separator`. */
import {ChangeDetectionStrategy, Component, computed} from '@angular/core';
import {z} from 'zod';
import {DynamicStringSchema} from '@a2ui/web_core/v1_0';
import {HlmItemImports} from '@spartan-ng/helm/item';
import {HlmSeparator} from '@spartan-ng/helm/separator';
import {FlorinElement, textOf} from '../glue';

export const TextApi = {
  name: 'Text',
  schema: z.object({
    text: DynamicStringSchema,
    variant: z.enum(['title', 'body', 'caption', 'figure']).optional(),
  }),
};

const TEXT_STYLE = {
  title: 'text-base leading-snug font-medium',
  body: 'text-sm',
  caption: 'text-muted-foreground text-xs',
  figure: 'text-3xl leading-tight font-semibold tracking-tight tabular-nums',
} as const;

@Component({
  selector: 'florin-text',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {class: 'block'},
  template: `<p [class]="style()">{{ text() }}</p>`,
})
export class TextComponent extends FlorinElement {
  protected readonly text = computed(() => textOf(this.props()['text']));
  protected readonly style = computed(() => {
    const variant = this.props()['variant'] as keyof typeof TEXT_STYLE | undefined;
    return TEXT_STYLE[variant ?? 'body'] ?? TEXT_STYLE.body;
  });
}

export const ItemApi = {
  name: 'Item',
  schema: z.object({
    label: DynamicStringSchema,
    value: DynamicStringSchema,
    description: DynamicStringSchema.optional(),
  }),
};

@Component({
  selector: 'florin-item',
  imports: [HlmItemImports],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {class: 'block'},
  template: `
    <div hlmItem size="sm">
      <div hlmItemContent>
        <div hlmItemTitle>{{ label() }}</div>
        @if (description()) {
          <p hlmItemDescription>{{ description() }}</p>
        }
      </div>
      <div hlmItemActions class="text-sm tabular-nums">{{ value() }}</div>
    </div>
  `,
})
export class ItemComponent extends FlorinElement {
  protected readonly label = computed(() => textOf(this.props()['label']));
  protected readonly value = computed(() => textOf(this.props()['value']));
  protected readonly description = computed(() => textOf(this.props()['description']));
}

export const SeparatorApi = {
  name: 'Separator',
  schema: z.object({}),
};

@Component({
  selector: 'florin-separator',
  imports: [HlmSeparator],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {class: 'block'},
  template: `<hlm-separator />`,
})
export class SeparatorComponent extends FlorinElement {}
