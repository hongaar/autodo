import { translate } from "./i18n";

test("a counted key without forms stays in the chosen language", () => {
  expect(translate("nl", "firstrun.hello.how_long", { count: 7 })).toBe(
    "7 vragen, ongeveer twee minuten. Je kunt elk antwoord later veranderen.",
  );
});

test("a key missing in the chosen language falls back to English, then to the key", () => {
  expect(translate("nl", "no.such.key")).toBe("no.such.key");
});
