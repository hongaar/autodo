/**
 * Mock answers, found by folder: `app/mock.ts` for the shell and `screens/<name>/mock.ts` for each
 * screen. Each exports `mock`, typed with its contract, so `tsc` checks the mocks against it.
 */

export type MockHandler = (args: never) => unknown;

/** The mocks of one contract: an answer per endpoint name, each built from the synthetic world. */
export type Mocks<E> = {
  [K in keyof E]?: (args: {
    params: E[K] extends { params: infer P } ? P : never;
    query: E[K] extends { query: infer Q } ? Q | undefined : never;
    body: E[K] extends { body: infer B } ? B : never;
  }) =>
    | (E[K] extends { answer: infer A } ? A : never)
    | Promise<E[K] extends { answer: infer A } ? A : never>;
};

const modules = import.meta.glob<{ mock: Record<string, MockHandler> }>(
  ["./mock.ts", "../screens/*/mock.ts"],
  {
    eager: true,
  },
);

const table: Record<string, MockHandler> = {};
for (const found of Object.values(modules)) Object.assign(table, found.mock);

export function mockFor(name: string): MockHandler | undefined {
  return table[name];
}
