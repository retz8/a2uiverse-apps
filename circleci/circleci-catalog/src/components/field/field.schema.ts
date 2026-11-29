import {z} from 'zod';
import {CommonSchemas} from '@a2ui/web_core/v1_0';

/** Runtime (zod) representation of `Field`, props-only. */
export const FieldApi = {
  name: 'Field',
  schema: z
    .object({
      label: CommonSchemas.DynamicString,
      child: CommonSchemas.ComponentId,
    })
    .strict(),
} as const;
