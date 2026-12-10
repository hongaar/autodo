/**
 * Tag a component test with the scenarios it covers, so `spec_trace` counts it (SPT-002.c):
 *
 *   spec(["UIX-024.b"], "every piece works from the keyboard", async () => { … });
 *
 * The IDs must be literal strings: the trace tool reads them from the source.
 */
export function spec(
  ids: string[],
  name: string,
  body: () => unknown | Promise<unknown>,
  timeout?: number,
): void {
  void ids;
  test(name, { timeout }, body);
}
