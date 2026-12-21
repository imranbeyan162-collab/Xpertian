// This device's clock, in milliseconds. Only ask from a tap, a timer or an effect,
// never while a page is being drawn, because the answer is different every time.
export function rightNow(): number {
  return Date.now();
}
