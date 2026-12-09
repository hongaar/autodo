import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import { areaId, inArea } from "../../world/answers";
import type { Endpoints, MailRow } from "./contract";

function row(m: (typeof world.mail)[number]): MailRow {
  return {
    id: m.id,
    area: areaId(m.area),
    sender: m.from,
    at: m.at,
    summary: m.short,
    on_today: m.card !== null,
  };
}

export const mock: Mocks<Endpoints> = {
  "mail.list": ({ query }) => {
    const mail = world.mail.filter((m) => inArea(m.area, query?.area));
    const folder = query?.folder ?? "needs_you";
    const count = (f: string) => mail.filter((m) => m.folder === f).length;
    return {
      counts: {
        needs_you: count("needs_you"),
        for_reading: count("for_reading"),
        put_away: count("put_away"),
      },
      rows: mail.filter((m) => m.folder === folder).map(row),
      noise: 14,
    };
  },
  "mail.get": ({ params }) => {
    const m = world.mail.find((x) => x.id === params.mail) ?? world.mail[0];
    if (!m) throw new Error("the world has no mail");
    return {
      row: row(m),
      address: m.address,
      subject: m.subject,
      in_short: m.short,
      card: m.card,
      body: m.body.join("\n\n"),
      attachments: m.attachments,
      where: { where: m.where, why: m.why },
      can_put_away: m.card === null && m.folder !== "put_away",
    };
  },
  "mail.put_away": () => ({ ok: true }),
  "mail.undo": () => ({ ok: true }),
};
