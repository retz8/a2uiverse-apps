import {describe, it, expect} from 'vitest';
import type {DataContext} from '@a2ui/web_core/v1_0';
import {required} from './required.js';

const ctx = {} as DataContext;

describe('required function', () => {
  it('declares its api', () => {
    expect(required.name).toBe('required');
    expect(required.returnType).toBe('validationResult');
  });

  it('validates its args (value required, but of any type)', () => {
    expect(required.schema.safeParse({value: 'a'}).success).toBe(true);
    expect(required.schema.safeParse({value: 0}).success).toBe(true);
    expect(required.schema.safeParse({value: []}).success).toBe(true);
    expect(required.schema.safeParse({}).success).toBe(false);
  });

  it('is true for a present value', () => {
    expect(required.execute({value: 'title'}, ctx)).toMatchObject({valid: true});
    expect(required.execute({value: ['a']}, ctx)).toMatchObject({valid: true});
  });

  it('is false for an absent or empty value', () => {
    expect(required.execute({value: ''}, ctx)).toMatchObject({valid: false});
    expect(required.execute({value: null}, ctx)).toMatchObject({valid: false});
    expect(required.execute({value: undefined}, ctx)).toMatchObject({valid: false});
    expect(required.execute({value: []}, ctx)).toMatchObject({valid: false});
  });
});
