import {z} from 'zod';
import {CommonSchemas} from '@a2ui/web_core/v1_0';
import {responsive} from '../../shared/responsive.js';

/**
 * Runtime (zod) representation of Primer PageHeader.Actions, props-only. Part of the PageHeader
 * compound family (see pageheader.md for shared conventions). `.strict()` forbids any prop
 * outside this surface.
 */
export const PageHeaderActionsApi = {
  name: 'PageHeaderActions',
  schema: z
    .object({
      children: CommonSchemas.ChildList.optional(),
      hidden: responsive(z.boolean()).optional(),
    })
    .strict(),
} as const;

export type PageHeaderActionsProps = z.infer<typeof PageHeaderActionsApi.schema>;
