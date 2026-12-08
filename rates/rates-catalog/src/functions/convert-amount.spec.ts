import type {DataContext} from '@a2ui/web_core/v1_0';
import {convertAmount} from './convert-amount';

const context = {} as DataContext;

describe('convertAmount', () => {
  it('declares its api', () => {
    expect(convertAmount.name).toBe('convertAmount');
    expect(convertAmount.returnType).toBe('number');
  });

  it('takes an amount and a rate, each a number or a binding', () => {
    expect(convertAmount.schema.safeParse({amount: 100, rate: 0.92}).success).toBe(true);
    const bound = {amount: {'@path': '/amount'}, rate: {'@path': '/quote/rate'}};
    expect(convertAmount.schema.safeParse(bound).success).toBe(true);
    expect(convertAmount.schema.safeParse({amount: 100}).success).toBe(false);
    expect(convertAmount.schema.safeParse({amount: 100, rate: 1, extra: 1}).success).toBe(false);
  });

  it('is the amount times the rate', () => {
    expect(convertAmount.execute({amount: 250, rate: 0.9216}, context)).toBeCloseTo(230.4);
    expect(convertAmount.execute({amount: 0, rate: 160.63}, context)).toBe(0);
  });

  it('gives no number while the amount or the rate holds none', () => {
    expect(
      convertAmount.execute({amount: undefined, rate: 0.92} as never, context),
    ).toBeUndefined();
  });
});
