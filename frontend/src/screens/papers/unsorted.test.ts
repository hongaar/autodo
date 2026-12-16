import { translate } from "../../app/i18n";
import { named } from "./unsorted";

test("Unsorted is said in the language of the page, also inside a path", () => {
  const nl = (key: string) => translate("nl", key);
  expect(named(nl, "Unsorted")).toBe("Ongesorteerd");
  expect(named(nl, "Household, Unsorted")).toBe("Household, Ongesorteerd");
  expect(named(nl, "Bills / Unsorted things")).toBe("Bills / Unsorted things");
  expect(named((key) => translate("en", key), "Unsorted")).toBe("Unsorted");
});
