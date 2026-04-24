import { describe, expect, it } from 'vitest';

import { cn } from '../lib/cn';

describe('cn', () => {
  it('merges class names', () => {
    expect(cn('a', 'b')).toBe('a b');
  });
  it('deduplicates conflicting tailwind classes', () => {
    expect(cn('p-2', 'p-4')).toBe('p-4');
  });
  it('handles conditionals', () => {
    expect(cn('a', false && 'b', null, undefined, 'c')).toBe('a c');
  });
});
