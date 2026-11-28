import {z} from 'zod';
import {CommonSchemas} from '@a2ui/web_core/v1_0';

/** Runtime (zod) representation of `LogBlock`, props-only. */
export const LogBlockApi = {
  name: 'LogBlock',
  schema: z
    .object({
      children: CommonSchemas.ChildList,
    })
    .strict(),
} as const;
