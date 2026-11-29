import {z} from 'zod';
import {
  createFunctionImplementation,
  EmailV1Point0Implementation,
  type ValidationResult,
} from '@a2ui/web_core/v1_0';
import {CoercedRequiredString} from '../shared/coerced-args.js';

/**
 * The basic catalog's `email` validator, adopted per task 7.9. Args authored here, `execute`
 * delegated to `@a2ui/web_core` (a deliberately simple regex shape check, per its own note).
 */
export const email = createFunctionImplementation(
  {
    name: 'email',
    returnType: 'validationResult',
    schema: z.object({
      value: CoercedRequiredString,
    }),
  },
  (args, context, abortSignal) =>
    EmailV1Point0Implementation.execute(args, context, abortSignal) as ValidationResult,
);
