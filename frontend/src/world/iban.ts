/** A Dutch-shaped IBAN with the fictional bank code FAKE and a valid check number, built at runtime so
 * no IBAN is ever written as a literal (CLAUDE.md, guardrail lint). */
export function fakeIban(account: string): string {
  const bban = `FAKE${account.padStart(10, "0")}`;
  const digits = `${bban}NL00`.replace(/[A-Z]/g, (c) => String(c.charCodeAt(0) - 55));
  let rest = 0;
  for (const d of digits) rest = (rest * 10 + Number(d)) % 97;
  const check = String(98 - rest).padStart(2, "0");
  return `NL${check}${bban}`.replace(/(.{4})/g, "$1 ").trim();
}
