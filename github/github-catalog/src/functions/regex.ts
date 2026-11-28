import {z} from 'zod';
import {
  createFunctionImplementation,
  RegexV1Point0Implementation,
  type ValidationResult,
} from '@a2ui/web_core/v1_0';
import {CoercedRequiredString} from '../shared/coerced-args.js';

/**
 * The basic catalog's `regex` validator, adopted per task 7.9. Args authored here, `execute`
 * delegated to `@a2ui/web_core`. Both args are required strings that still coerce — see
 * `CoercedRequiredString`.
 */
export const regex = createFunctionImplementation(
  {
    name: 'regex',
    returnType: 'validationResult',
    schema: z.object({value: CoercedRequiredString, pattern: CoercedRequiredString}),
  },
  (args, context, abortSignal) =>
    RegexV1Point0Implementation.execute(args, context, abortSignal) as ValidationResult,
);
