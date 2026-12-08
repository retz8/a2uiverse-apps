import {z} from 'zod';
import {createFunctionImplementation, DynamicNumberSchema} from '@a2ui/web_core/v1_0';

/**
 * Florin's one function of its own: an amount in one currency times the rate of a pair, the amount
 * in the other. Bound with `amount` on the typed amount's path and `rate` on the pair's rate, it
 * re-evaluates in the renderer as the amount is typed, with no call to the agent. Its args take the
 * wire form, a number or a binding; `execute` receives them resolved, and an amount or a rate that
 * resolves to no number gives no number.
 */
export const convertAmount = createFunctionImplementation(
  {
    name: 'convertAmount',
    returnType: 'number',
    schema: z.object({amount: DynamicNumberSchema, rate: DynamicNumberSchema}).strict(),
  },
  ({amount, rate}) =>
    // A binding to a path holding nothing resolves to undefined, whatever the args' types say.
    typeof amount === 'number' && typeof rate === 'number'
      ? amount * rate
      : (undefined as unknown as number),
);
