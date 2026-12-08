/** The leaves a person acts on: `NumberField`, `Select` and `Button`. */
import {
  ChangeDetectionStrategy,
  Component,
  computed,
  effect,
  type ElementRef,
  viewChild,
} from '@angular/core';
import {z} from 'zod';
import {
  ActionSchema,
  DynamicNumberSchema,
  DynamicStringSchema,
  DynamicValueSchema,
} from '@a2ui/web_core/v1_0';
import {HlmButton} from '@spartan-ng/helm/button';
import {HlmInput} from '@spartan-ng/helm/input';
import {HlmLabel} from '@spartan-ng/helm/label';
import {HlmSelectImports} from '@spartan-ng/helm/select';
import {actionOf, FlorinElement, numberOf, textOf, valueOf, writerOf} from '../glue';

let nextId = 0;

export const NumberFieldApi = {
  name: 'NumberField',
  schema: z.object({
    label: DynamicStringSchema,
    value: DynamicNumberSchema,
  }),
};

@Component({
  selector: 'florin-number-field',
  imports: [HlmInput, HlmLabel],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {class: 'block'},
  template: `
    <div class="flex flex-col gap-2">
      <label hlmLabel [for]="id">{{ label() }}</label>
      <input
        #field
        hlmInput
        type="number"
        inputmode="decimal"
        [id]="id"
        (input)="typed(field.value)"
      />
    </div>
  `,
})
export class NumberFieldComponent extends FlorinElement {
  protected readonly id = `florin-number-${nextId++}`;
  protected readonly label = computed(() => textOf(this.props()['label']));
  private readonly value = computed(() => numberOf(this.props()['value']));
  private readonly field = viewChild.required<ElementRef<HTMLInputElement>>('field');

  constructor() {
    super();
    // The field shows the bound value, and is left alone while what is typed already reads as it,
    // so a half-typed number such as "12." is not rewritten.
    effect(() => {
      const value = this.value();
      const field = this.field().nativeElement;
      if (value === undefined) return;
      if (numberOf(field.value) !== value) field.value = String(value);
    });
  }

  protected typed(text: string): void {
    const value = numberOf(text);
    if (value === undefined) return;
    writerOf<number>(this.props()['value'])?.(value);
  }
}

export const SelectApi = {
  name: 'Select',
  schema: z.object({
    label: DynamicStringSchema,
    value: DynamicStringSchema,
    options: DynamicValueSchema,
    action: ActionSchema.optional(),
  }),
};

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

@Component({
  selector: 'florin-select',
  imports: [HlmSelectImports, HlmLabel],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {class: 'block'},
  template: `
    <div class="flex flex-col gap-2">
      <span hlmLabel [id]="labelId">{{ label() }}</span>
      <hlm-select [value]="value()" (valueChange)="chosen($event)">
        <hlm-select-trigger class="w-full" [attr.aria-labelledby]="labelId">
          <hlm-select-value />
        </hlm-select-trigger>
        <hlm-select-content *hlmSelectPortal>
          @for (option of options(); track option.value) {
            <hlm-select-item [value]="option.value">{{ option.label }}</hlm-select-item>
          }
        </hlm-select-content>
      </hlm-select>
    </div>
  `,
})
export class SelectComponent extends FlorinElement {
  protected readonly labelId = `florin-select-${nextId++}`;
  protected readonly label = computed(() => textOf(this.props()['label']));
  protected readonly value = computed(() => textOf(this.props()['value']));
  protected readonly options = computed(() => optionsOf(this.props()['options']));

  protected chosen(value: unknown): void {
    if (typeof value !== 'string' || value === this.value()) return;
    const props = this.props();
    writerOf<string>(props['value'])?.(value);
    void actionOf(props['action'])?.();
  }
}

export const ButtonApi = {
  name: 'Button',
  schema: z.object({
    label: DynamicStringSchema,
    action: ActionSchema,
    variant: z.enum(['default', 'outline', 'secondary', 'ghost']).optional(),
  }),
};

@Component({
  selector: 'florin-button',
  imports: [HlmButton],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {class: 'block'},
  template: `<button hlmBtn type="button" [variant]="variant()" (click)="press()">
    {{ label() }}
  </button>`,
})
export class ButtonComponent extends FlorinElement {
  protected readonly label = computed(() => textOf(this.props()['label']));
  protected readonly variant = computed(
    () => (this.props()['variant'] as 'default' | 'outline' | 'secondary' | 'ghost') ?? 'default',
  );

  protected press(): void {
    void actionOf(this.props()['action'])?.();
  }
}
