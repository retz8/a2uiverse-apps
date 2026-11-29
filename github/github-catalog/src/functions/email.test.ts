import {describe, it, expect} from 'vitest';
import type {DataContext} from '@a2ui/web_core/v1_0';
import {email} from './email.js';

const ctx = {} as DataContext;

describe('email function', () => {
  it('declares its api', () => {
    expect(email.name).toBe('email');
    expect(email.returnType).toBe('validationResult');
  });

  it('validates its args (value required)', () => {
    expect(email.schema.safeParse({value: 'a@b.co'}).success).toBe(true);
    expect(email.schema.safeParse({}).success).toBe(false);
  });

  it('accepts an address-shaped string', () => {
    expect(email.execute({value: 'maintainer@github.com'}, ctx)).toMatchObject({valid: true});
  });

  it('rejects a string that is not address-shaped', () => {
    expect(email.execute({value: 'maintainer'}, ctx)).toMatchObject({valid: false});
    expect(email.execute({value: 'maintainer@github'}, ctx)).toMatchObject({valid: false});
  });
});
