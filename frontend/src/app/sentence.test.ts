import { spec } from "../test/spec";
import { type Language, translate, type Vars } from "./i18n";
import { answerText } from "./sentence";

const t = (language: Language) => (key: string, vars?: Vars) => translate(language, key, vars);

spec(["BRF-018.e"], "a question where yes and no confuse has answers that say what they do", () => {
  const leaveOut = { code: "subscription_dismiss", facts: { name: "Example Charity" } };
  expect(answerText(t("en"), leaveOut, "yes")).toBe("Leave it out");
  expect(answerText(t("en"), leaveOut, "no")).toBe("It is a subscription");
  for (const code of ["dismiss_match", "subscription_stop", "autonomy_raise", "archive_remove"]) {
    for (const language of ["en", "nl"] as const) {
      for (const answer of ["yes", "no"]) {
        const said = answerText(t(language), { code, facts: {} }, answer);
        expect(said).not.toBe(translate(language, `answer.${answer}`));
      }
    }
  }
});
