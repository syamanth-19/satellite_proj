// Phones and tablets are touch screens with much weaker graphics than a computer.
export const touchDevice = globalThis.matchMedia?.('(pointer: coarse)').matches ?? false
