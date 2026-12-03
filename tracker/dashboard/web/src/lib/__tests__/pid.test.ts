import { describe, expect, it } from 'vitest'
import { CUSTOM_BASE, isCustom, parsePid, pidLabel } from '../pid'

describe('pid', () => {
  it('labels custom ids as C<n> and leaves LeetCode ids alone', () => {
    expect(pidLabel(105)).toBe('105')
    expect(pidLabel(CUSTOM_BASE + 1)).toBe('C1')
    expect(pidLabel('100012')).toBe('C12')
    expect(isCustom(CUSTOM_BASE)).toBe(false)
    expect(isCustom(CUSTOM_BASE + 1)).toBe(true)
  })

  it('parses what people type into id inputs', () => {
    expect(parsePid('105')).toBe(105)
    expect(parsePid('#105')).toBe(105)
    expect(parsePid(' c1 ')).toBe(CUSTOM_BASE + 1)
    expect(parsePid('C12')).toBe(CUSTOM_BASE + 12)
    expect(parsePid('C0')).toBeNull()
    expect(parsePid('word break')).toBeNull()
  })

  it('round-trips', () => {
    for (const id of [1, 3700, CUSTOM_BASE + 1, CUSTOM_BASE + 99]) expect(parsePid(pidLabel(id))).toBe(id)
  })
})
