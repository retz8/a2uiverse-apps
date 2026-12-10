/** Each component's name and the schema of its properties, as the catalog document declares them. */
import {z} from 'zod';
import {ActionSchema, ChildListSchema, DynamicStringSchema} from '@a2ui/web_core/v1_0';

export const StackApi = {
  name: 'Stack',
  schema: z.object({
    children: ChildListSchema,
    direction: z.enum(['vertical', 'horizontal']).optional(),
    align: z.enum(['start', 'center', 'end']).optional(),
    gap: z.enum(['small', 'medium', 'large']).optional(),
  }),
};

export const ListApi = {
  name: 'List',
  schema: z.object({children: ChildListSchema}),
};

export const TextApi = {
  name: 'Text',
  schema: z.object({
    text: DynamicStringSchema,
    variant: z.enum(['heading', 'body', 'quiet']).optional(),
  }),
};

export const ImageApi = {
  name: 'Image',
  schema: z.object({
    url: DynamicStringSchema,
    description: DynamicStringSchema,
  }),
};

export const LinkApi = {
  name: 'Link',
  schema: z.object({
    text: DynamicStringSchema,
    url: DynamicStringSchema,
    variant: z.enum(['name', 'quiet']).optional(),
  }),
};

export const ButtonApi = {
  name: 'Button',
  schema: z.object({
    label: DynamicStringSchema,
    action: ActionSchema,
  }),
};
