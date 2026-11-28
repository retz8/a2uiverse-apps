import {z} from 'zod';
import {CommonSchemas} from '@a2ui/web_core/v1_0';
import {responsive} from '../../shared/responsive.js';

/**
 * Runtime (zod) representation of Primer PageHeader.Navigation, props-only. Part of the PageHeader
 * compound family (see pageheader.md for shared conventions). `.strict()` forbids any prop
 * outside this surface.
 */
export const PageHeaderNavigationApi = {
  name: 'PageHeaderNavigation',
  schema: z
    .object({
      children: CommonSchemas.ChildList.optional(),
      as: z.enum(['nav', 'div']).optional(),
      ariaLabel: CommonSchemas.DynamicString.optional(),
      ariaLabelledBy: CommonSchemas.DynamicString.optional(),
      hidden: responsive(z.boolean()).optional(),
    })
    .strict(),
} as const;

export type PageHeaderNavigationProps = z.infer<typeof PageHeaderNavigationApi.schema>;
