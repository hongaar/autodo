import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { WORLD_JSON, worldJson } from "./export";
import { fakeIban } from "./iban";
import { world } from "./index";

test("the seed reads the same world as the mocks", () => {
  const written = readFileSync(resolve(process.cwd(), WORLD_JSON), "utf8");
  expect(written, "run `npm run world:export` in frontend/").toBe(worldJson());
  expect(world.user.email.endsWith("@example.com")).toBe(true);
});

test("fake accounts have a valid check number and the FAKE bank code", () => {
  const iban = fakeIban("0123456789").replaceAll(" ", "");
  expect(iban.slice(4, 8)).toBe("FAKE");
  const moved = iban.slice(4) + iban.slice(0, 4);
  const digits = moved.replace(/[A-Z]/g, (c) => String(c.charCodeAt(0) - 55));
  let rest = 0;
  for (const d of digits) rest = (rest * 10 + Number(d)) % 97;
  expect(rest).toBe(1);
});
