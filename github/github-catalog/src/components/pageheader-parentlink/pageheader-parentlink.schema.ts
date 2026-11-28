import {z} from 'zod';
import {CommonSchemas} from '@a2ui/web_core/v1_0';
import {responsive} from '../../shared/responsive.js';

/**
 * Runtime (zod) representation of Primer PageHeader.ParentLink, props-only. Part of the PageHeader
 * compound family (see pageheader.md for shared conventions). `.strict()` forbids any prop
 * outside this surface.
 */
export const PageHeaderParentLinkApi = {
  name: 'PageHeaderParentLink',
  schema: z
    .object({
      text: CommonSchemas.DynamicString,
      href: CommonSchemas.DynamicString,
      ariaLabel: CommonSchemas.DynamicString.optional(),
      hidden: responsive(z.boolean()).optional(),
    })
    .strict(),
} as const;

export type PageHeaderParentLinkProps = z.infer<typeof PageHeaderParentLinkApi.schema>;
