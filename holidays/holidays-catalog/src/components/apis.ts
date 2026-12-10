/** Each component's name and the schema of its properties, as the catalog document declares them. */
import {z} from 'zod';
import {
  ActionSchema,
  ChildListSchema,
  DynamicStringSchema,
  DynamicValueSchema,
} from '@a2ui/web_core/v1_0';

export const StackApi = {
  name: 'Stack',
  schema: z.object({
    children: ChildListSchema,
    direction: z.enum(['vertical', 'horizontal']).optional(),
    align: z.enum(['start', 'center', 'end', 'baseline']).optional(),
  }),
};

export const ListApi = {
  name: 'List',
  schema: z.object({children: ChildListSchema}),
};

export const DisclosureApi = {
  name: 'Disclosure',
  schema: z.object({
    summary: DynamicStringSchema,
    children: ChildListSchema,
  }),
};

export const TextApi = {
  name: 'Text',
  schema: z.object({
    text: DynamicStringSchema,
    variant: z.enum(['heading', 'body', 'quiet']).optional(),
  }),
};

export const SelectApi = {
  name: 'Select',
  schema: z.object({
    label: DynamicStringSchema,
    value: DynamicStringSchema,
    options: DynamicValueSchema,
    action: ActionSchema.optional(),
  }),
};

export const ItemApi = {
  name: 'Item',
  schema: z.object({
    mark: DynamicStringSchema,
    title: DynamicStringSchema,
    note: DynamicStringSchema.optional(),
  }),
};
