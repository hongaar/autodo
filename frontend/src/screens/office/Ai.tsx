import { type FormEvent, type ReactNode, useEffect, useState } from "react";
import { ApiError, client } from "../../app/api";
import { DOCS, docsLink } from "../../app/docs";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { useBusy } from "../../ui/useBusy";
import { type Endpoints as SettingsEndpoints, endpoints as settingsEndpoints } from "../settings/contract";
import type { AiService, AiState, ModelChoice, ModelPrice, NewService, ServiceModels } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, TextButton, useFormat } from "./parts";

const settingsApi = client<SettingsEndpoints>(settingsEndpoints);

/** The side sheets of the AI part of Connections. Forms and lists open here, never inside a row. */
export type AiSheet =
  | {
      ai: "model" | "search" | "add" | "add_key_anthropic" | "add_key_openai" | "add_openrouter" | "add_here";
    }
  | { ai: "service" | "key"; service: string }
  | { ai: "price"; service: string; model: string }
  | { ai: "cost" };

type T = ReturnType<typeof useT>;
type F = ReturnType<typeof useFormat>;

/** Where each service with a key makes its keys (CON-018). */
const KEY_PAGES: Record<string, string> = {
  anthropic: "https://platform.claude.com/settings/keys",
  openai: "https://platform.openai.com/api-keys",
};

const keyService = (name: string): "anthropic" | "openai" | null =>
  name.startsWith("Anthropic") ? "anthropic" : name.startsWith("OpenAI") ? "openai" : null;

/** A model's price per million words, and where the price comes from (CON-019). */
export function priceText(t: T, f: F, price: ModelPrice | null): string {
  if (!price) return t("ai.price.unknown");
  if (price.source === "free") return t("ai.price.free");
  const amount = t("ai.price", {
    input: f.money(price.input),
    output: f.money(price.output),
  });
  const from =
    price.source === "list"
      ? t("ai.price.list", { day: price.checked ? f.day(price.checked) : "" })
      : t(`ai.price.${price.source}`);
  return `${amount} · ${from}`;
}

const serviceTitle = (t: T, name: string, here: boolean) => (here ? t("ai.service.here", { name }) : name);

/** The AI rows of Connections (CFG-011): the model I use, searching by meaning, and hiding names
 * (RED-011), then the AI services. */
export function AiGroups({
  ai,
  services,
  open,
  onChange,
  fresh,
}: {
  ai: AiState;
  services: AiService[];
  open: (sheet: AiSheet) => void;
  onChange: () => void;
  /** A service connected in this visit: its row gets the Connected stamp. */
  fresh: string | null;
}) {
  const t = useT();
  const f = useFormat();
  const [asking, setAsking] = useState(false);
  const { model, search } = ai;
  const online = Boolean(model && !model.here);
  const where = (here: boolean, service: string) =>
    here ? t("ai.where.here", { service }) : t("ai.where.online", { service });
  const switchNames = async (on: boolean) => {
    await api.call("office.hide_names", { body: { on } });
    setAsking(false);
    onChange();
  };
  const searchOff = async () => {
    await api.call("office.choose_search", { body: { service: null } });
    onChange();
  };
  const remove = async (id: string) => {
    await api.call("office.remove_service", { params: { service: id } });
    onChange();
  };
  const modelLine = model
    ? model.here
      ? t("ai.model.here", { service: model.service_name })
      : t(ai.hide_names ? "ai.model.online.hidden" : "ai.model.online.open", {
          service: model.service_name,
        })
    : t(services.length ? "ai.model.none.choose" : "ai.model.none.add");
  const nameService = model && online ? model.service_name : t("ai.hide.an_online_model");
  return (
    <>
      <Group name={t("connections.ai")}>
        {model ? (
          <Row
            testId="model"
            title={model.name}
            line={modelLine}
            meta={`${priceText(t, f, model.price)} · ${t("ai.model.used", { count: model.used_this_month })}`}
            links={<TextButton onClick={() => open({ ai: "model" })}>{t("ai.choose_another")}</TextButton>}
          />
        ) : (
          <Row
            testId="model"
            title={t("ai.model.none")}
            line={modelLine}
            state="needs_you"
            stateText={t("connections.needs_you")}
            act={
              <Button kind="open" onClick={() => open({ ai: services.length ? "model" : "add" })}>
                {t(services.length ? "ai.choose" : "ai.add")}
              </Button>
            }
          />
        )}
        {search ? (
          <Row
            testId="search"
            title={t("ai.search")}
            line={t("ai.search.on", {
              name: search.name,
              where: where(search.here, search.service_name),
            })}
            meta={priceText(t, f, search.price)}
            state="fine"
            stateText={t("privacy.on")}
            links={
              <>
                <TextButton onClick={() => open({ ai: "search" })}>{t("ai.choose_another")}</TextButton>
                <TextButton onClick={() => void searchOff()}>{t("ai.turn_off")}</TextButton>
              </>
            }
          />
        ) : (
          <Row
            testId="search"
            title={t("ai.search")}
            line={t("ai.search.off")}
            stateText={t("privacy.off")}
            links={<TextButton onClick={() => open({ ai: "search" })}>{t("ai.turn_on")}</TextButton>}
          />
        )}
        {ai.hide_names && asking ? (
          <Row
            testId="hide-names"
            title={t("ai.hide")}
            line={t("ai.hide.ask", { service: nameService })}
            state="fine"
            stateText={t("privacy.on")}
            act={
              <Button kind="act" onClick={() => void switchNames(false)}>
                {t("ai.hide.stop")}
              </Button>
            }
            links={<TextButton onClick={() => setAsking(false)}>{t("ai.hide.keep")}</TextButton>}
          />
        ) : (
          <Row
            testId="hide-names"
            title={t("ai.hide")}
            line={
              ai.hide_names
                ? t("ai.hide.on") + (model?.here ? ` ${t("ai.hide.on.here")}` : "")
                : online
                  ? t("ai.hide.off.online", { service: nameService })
                  : t("ai.hide.off.here")
            }
            state={!ai.hide_names && online ? "needs_you" : "fine"}
            stateText={t(ai.hide_names ? "privacy.on" : "privacy.off")}
            links={
              <TextButton
                role="switch"
                aria-checked={ai.hide_names}
                onClick={() => (ai.hide_names ? setAsking(true) : void switchNames(true))}
              >
                {t(ai.hide_names ? "ai.turn_off" : "ai.turn_on")}
              </TextButton>
            }
          />
        )}
        <Row
          testId="cost"
          title={
            ai.limit
              ? t("ai.cost", { spent: f.money(ai.spent), limit: f.money(ai.limit) })
              : t("ai.cost.no_limit", { spent: f.money(ai.spent) })
          }
          line={
            ai.limit
              ? t("ai.cost.line", { limit: f.money(ai.limit), currency: ai.spent.currency })
              : t("ai.cost.line.no_limit", { currency: ai.spent.currency })
          }
          links={<TextButton onClick={() => open({ ai: "cost" })}>{t("ai.cost.change")}</TextButton>}
        />
      </Group>
      <Group name={t("connections.services")}>
        {services.map((s) => (
          <Row
            key={s.id}
            testId={s.id}
            title={serviceTitle(t, s.name, s.how === "this_computer")}
            line={t(`ai.service.${s.how}`, { count: s.models })}
            meta={
              s.checked_at
                ? t("ai.service.checked", {
                    day: f.day(s.checked_at),
                    time: f.time(s.checked_at),
                  })
                : t("ai.service.not_checked")
            }
            state={s.state}
            stateText={fresh === s.id ? undefined : t(`connections.${s.state}`)}
            stamp={fresh === s.id ? "connected" : undefined}
            act={
              s.action && (
                <Button
                  kind="act"
                  onClick={() =>
                    open(s.action === "change_key" ? { ai: "key", service: s.id } : { ai: "model" })
                  }
                >
                  {t(s.action === "change_key" ? "ai.change_key" : "ai.choose")}
                </Button>
              )
            }
            links={
              <>
                <TextButton onClick={() => open({ ai: "service", service: s.id })}>
                  {t("ai.its_models")}
                </TextButton>
                {s.how === "key" && s.action !== "change_key" && (
                  <TextButton onClick={() => open({ ai: "key", service: s.id })}>
                    {t("ai.change_key")}
                  </TextButton>
                )}
                <TextButton onClick={() => void remove(s.id)}>{t("connections.remove")}</TextButton>
              </>
            }
          />
        ))}
        <Row
          testId="add-service"
          title=""
          line={t(services.length ? "ai.add.another" : "ai.add.none")}
          act={
            <Button kind="open" onClick={() => open({ ai: "add" })}>
              {t("ai.add")}
            </Button>
          }
        />
      </Group>
    </>
  );
}

/** One of the AI side sheets. `onDone` closes it and reloads Connections. */
export function AiSheetView({
  sheet,
  ai,
  services,
  open,
  onClose,
  onDone,
  onAdded,
}: {
  sheet: AiSheet;
  ai: AiState;
  services: AiService[];
  open: (sheet: AiSheet) => void;
  onClose: () => void;
  onDone: () => void;
  onAdded: (id: string) => void;
}) {
  switch (sheet.ai) {
    case "model":
    case "search":
      return (
        <Choose
          search={sheet.ai === "search"}
          hide={ai.hide_names}
          open={open}
          onClose={onClose}
          onDone={onDone}
        />
      );
    case "service":
      return (
        <ServiceSheet
          service={sheet.service}
          hide={ai.hide_names}
          open={open}
          onClose={onClose}
          onDone={onDone}
        />
      );
    case "key":
      return (
        <KeySheet
          service={sheet.service}
          name={services.find((s) => s.id === sheet.service)?.name ?? ""}
          onClose={onClose}
          onDone={onDone}
        />
      );
    case "price":
      return <PriceSheet service={sheet.service} model={sheet.model} onClose={onClose} onDone={onDone} />;
    case "add":
      return <AddList services={services} open={open} onClose={onClose} />;
    case "add_key_anthropic":
    case "add_key_openai":
      return (
        <AddKey
          service={sheet.ai === "add_key_anthropic" ? "anthropic" : "openai"}
          open={open}
          onClose={onClose}
          onAdded={onAdded}
        />
      );
    case "add_openrouter":
      return <AddOpenRouter services={services} open={open} onClose={onClose} onAdded={onAdded} />;
    case "add_here":
      return <AddHere open={open} onClose={onClose} onAdded={onAdded} />;
    case "cost":
      return <CostSheet ai={ai} onClose={onClose} onDone={onDone} />;
  }
}

/** What AI may cost (CFG-038): the monthly limit, empty for none, and the currency the services bill in. */
function CostSheet({ ai, onClose, onDone }: { ai: AiState; onClose: () => void; onDone: () => void }) {
  const t = useT();
  const [limit, setLimit] = useState(ai.limit ? (ai.limit.minor / 100).toFixed(2) : "");
  const [currency, setCurrency] = useState(ai.spent.currency);
  const [refused, setRefused] = useState<string | null>(null);
  const [busy, run] = useBusy();
  const save = (event: FormEvent) => {
    event.preventDefault();
    void run(async () => {
      try {
        await settingsApi.call("settings.set", {
          params: { key: "ai.currency" },
          body: { value: currency.trim().toUpperCase() },
        });
        await settingsApi.call("settings.set", {
          params: { key: "ai.monthly_limit" },
          body: { value: limit.trim() ? limit.trim().replace(",", ".") : null },
        });
        onDone();
      } catch (error) {
        setRefused(error instanceof ApiError ? t("ai.cost.refused") : t("error.load"));
      }
    });
  };
  return (
    <Opened title={t("ai.cost.title")} onClose={onClose}>
      <form className={styles.form} onSubmit={save} data-ai-sheet="cost">
        <p>{t("ai.cost.sheet_line")}</p>
        <label>
          {t("ai.cost.limit")}
          <input
            className={styles.field}
            name="limit"
            inputMode="decimal"
            value={limit}
            onChange={(e) => setLimit(e.target.value)}
          />
        </label>
        <label>
          {t("ai.cost.currency")}
          <input
            className={styles.field}
            name="currency"
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
          />
        </label>
        {refused && <p role="alert">{refused}</p>}
        <Button type="submit" kind="act" busy={busy}>
          {t("profile.save")}
        </Button>
      </form>
    </Opened>
  );
}

/** The line under a model to choose: whether its text leaves this computer, and how. */
function hidesLine(t: T, here: boolean, hide: boolean) {
  return t(here ? "ai.choice.here" : hide ? "ai.choice.hidden" : "ai.choice.open");
}

function ChoiceRow({
  service,
  model,
  here,
  hide,
  search,
  onPicked,
  priceLink,
}: {
  service: string;
  model: ModelChoice;
  here: boolean;
  hide: boolean;
  search: boolean;
  onPicked: () => void;
  priceLink?: ReactNode;
}) {
  const t = useT();
  const f = useFormat();
  const [refused, setRefused] = useState(false);
  const use = async () => {
    setRefused(false);
    try {
      if (search)
        await api.call("office.choose_search", {
          body: { service, model: model.id },
        });
      else
        await api.call("office.choose_model", {
          body: { service, model: model.id },
        });
      onPicked();
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    }
  };
  return (
    <Row
      testId={`${search ? "search" : "work"}:${model.id}`}
      title={model.name}
      line={hidesLine(t, here, hide)}
      meta={priceText(t, f, model.price)}
      stateText={model.in_use ? t("ai.in_use") : undefined}
      state="fine"
      act={
        !model.in_use && (
          <Button kind="act" onClick={() => void use()}>
            {t("ai.use_this")}
          </Button>
        )
      }
      links={priceLink}
    >
      {refused && <p role="alert">{t("ai.refused")}</p>}
    </Row>
  );
}

/** Choose the model I use, or the one for searching by meaning (CFG-011.i): every service's models,
 * grouped by service. */
function Choose({
  search,
  hide,
  open,
  onClose,
  onDone,
}: {
  search: boolean;
  hide: boolean;
  open: (sheet: AiSheet) => void;
  onClose: () => void;
  onDone: () => void;
}) {
  const t = useT();
  const found = useAnswer(() => api.call("office.ai_models"), []);
  const groups = (found.data?.services ?? [])
    .map((s) => ({ s, models: search ? s.search : s.work }))
    .filter((g) => g.models.length);
  return (
    <Opened title={t(search ? "ai.choose.search" : "ai.choose.model")} onClose={onClose}>
      <div className={styles.form} data-choose={search ? "search" : "model"}>
        <p>{t(search ? "ai.choose.search.line" : "ai.choose.model.line")}</p>
        {found.data && groups.length === 0 && (
          <p>{t(search ? "ai.choose.search.none" : "ai.choose.model.none")}</p>
        )}
        {groups.map(({ s, models }) => (
          <Group key={s.service} name={serviceTitle(t, s.name, s.here)}>
            {models.map((m) => (
              <ChoiceRow
                key={m.id}
                service={s.service}
                model={m}
                here={s.here}
                hide={hide}
                search={search}
                onPicked={onDone}
              />
            ))}
          </Group>
        ))}
        <div className={styles.links}>
          <Button kind="open" onClick={() => open({ ai: "add" })}>
            {t("ai.add")}
          </Button>
        </div>
      </div>
    </Opened>
  );
}

/** One service and its own models (CFG-011.j): for my work, and for searching by meaning. */
function ServiceSheet({
  service,
  hide,
  open,
  onClose,
  onDone,
}: {
  service: string;
  hide: boolean;
  open: (sheet: AiSheet) => void;
  onClose: () => void;
  onDone: () => void;
}) {
  const t = useT();
  const found = useAnswer(() => api.call("office.service", { params: { service } }), [service]);
  const s: ServiceModels | undefined = found.data;
  const remove = async () => {
    await api.call("office.remove_service", { params: { service } });
    onDone();
  };
  const markable = s?.how === "this_computer";
  const mark = async (model: string) => {
    await api.call("office.mark_embedding", {
      params: { service },
      body: { model },
    });
    found.reload();
  };
  const priceLink = (m: ModelChoice) =>
    m.price === null || m.price.source === "typed" ? (
      <TextButton onClick={() => open({ ai: "price", service, model: m.id })}>{t("ai.price.set")}</TextButton>
    ) : undefined;
  return (
    <Opened title={s ? serviceTitle(t, s.name, s.here) : ""} onClose={onClose}>
      {s && (
        <div className={styles.form} data-service={s.service}>
          <p>
            {t(`ai.service.${s.how}`, {
              count: s.work.length + s.search.length,
            })}
          </p>
          <Group name={t("ai.for_work")}>
            {s.work.map((m) => (
              <ChoiceRow
                key={m.id}
                service={s.service}
                model={m}
                here={s.here}
                hide={hide}
                search={false}
                onPicked={onDone}
                priceLink={
                  <>
                    {priceLink(m)}
                    {markable && !m.in_use && (
                      <TextButton onClick={() => void mark(m.id)}>{t("ai.mark_search")}</TextButton>
                    )}
                  </>
                }
              />
            ))}
          </Group>
          {s.search.length > 0 && (
            <Group name={t("ai.for_search")}>
              {s.search.map((m) => (
                <ChoiceRow
                  key={m.id}
                  service={s.service}
                  model={m}
                  here={s.here}
                  hide={hide}
                  search
                  onPicked={onDone}
                />
              ))}
            </Group>
          )}
          {s.here && <p className={styles.foot}>{t("ai.service.download", { name: s.name })}</p>}
          <div className={styles.links}>
            {s.how === "key" && (
              <Button kind="plain" onClick={() => open({ ai: "key", service })}>
                {t("ai.change_key")}
              </Button>
            )}
            <Button kind="plain" onClick={() => void remove()}>
              {t("ai.remove", { name: s.name })}
            </Button>
          </div>
        </div>
      )}
    </Opened>
  );
}

function KeyField({ value, onChange, hint }: { value: string; onChange: (v: string) => void; hint: string }) {
  const t = useT();
  return (
    <label>
      {t("ai.key")}
      <input
        className={styles.field}
        name="key"
        type="password"
        autoComplete="new-password"
        placeholder={hint}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </label>
  );
}

function KeyPage({ service }: { service: "anthropic" | "openai" }) {
  const t = useT();
  return (
    <a className={styles.pageLink} href={KEY_PAGES[service]} target="_blank" rel="noreferrer noopener">
      {t(`ai.key_page.${service}`)}
    </a>
  );
}

/** Connect a service with a key (CON-018): its key page, a spend-limit tip, one field. No sign-in
 * with a Claude account: Anthropic does not allow that for other apps (CON-018.c). */
function AddKey({
  service,
  open,
  onClose,
  onAdded,
}: {
  service: "anthropic" | "openai";
  open: (sheet: AiSheet) => void;
  onClose: () => void;
  onAdded: (id: string) => void;
}) {
  const t = useT();
  const [key, setKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [refused, setRefused] = useState(false);
  const save = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setRefused(false);
    try {
      const body: NewService = { service, api_key: key };
      const added = await api.call("office.add_service", { body });
      onAdded(added.id);
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    } finally {
      setBusy(false);
    }
  };
  return (
    <Opened title={t(`ai.add.${service}.title`)} onClose={onClose}>
      <form className={styles.form} onSubmit={save} data-add-service={service}>
        <p>{t(`ai.add.${service}.why`)}</p>
        <p>{t("ai.add.key.step1", { page: t(`ai.key_page.${service}`) })}</p>
        <p>{t("ai.add.key.step2")}</p>
        <KeyPage service={service} />
        <a className={styles.pageLink} href={DOCS.aiKey} {...docsLink} data-docs>
          {t("docs.how")}
        </a>
        {busy ? (
          <p role="status">{t("ai.key.checking", { name: t(`ai.add.${service}.name`) })}</p>
        ) : (
          <KeyField value={key} onChange={setKey} hint={t(`ai.key.hint.${service}`)} />
        )}
        {refused && <p role="alert">{t("ai.key.refused")}</p>}
        <div className={styles.links}>
          <Button type="submit" kind="act" busy={busy} disabled={!key.trim()}>
            {t("ai.key.check")}
          </Button>
          <Button kind="plain" onClick={() => open({ ai: "add" })}>
            {t("ai.add.back")}
          </Button>
        </div>
      </form>
    </Opened>
  );
}

/** A new key for a service; the old one keeps working until the new one checks out (CON-020.a). */
function KeySheet({
  service,
  name,
  onClose,
  onDone,
}: {
  service: string;
  name: string;
  onClose: () => void;
  onDone: () => void;
}) {
  const t = useT();
  const kind = keyService(name);
  const [key, setKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [refused, setRefused] = useState(false);
  const save = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setRefused(false);
    try {
      await api.call("office.service_key", {
        params: { service },
        body: { api_key: key },
      });
      onDone();
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    } finally {
      setBusy(false);
    }
  };
  return (
    <Opened title={t("ai.key.change.title", { name })} onClose={onClose}>
      <form className={styles.form} onSubmit={save} data-change-key={service}>
        <p>{t("ai.key.change.line")}</p>
        {kind && <KeyPage service={kind} />}
        {busy ? (
          <p role="status">{t("ai.key.checking", { name })}</p>
        ) : (
          <KeyField value={key} onChange={setKey} hint={kind ? t(`ai.key.hint.${kind}`) : ""} />
        )}
        {refused && <p role="alert">{t("ai.key.refused")}</p>}
        <Button type="submit" kind="act" busy={busy} disabled={!key.trim()}>
          {t("ai.key.check")}
        </Button>
      </form>
    </Opened>
  );
}

/** Typed prices per million words; both empty go back to the next source (CON-019.c). */
function PriceSheet({
  service,
  model,
  onClose,
  onDone,
}: {
  service: string;
  model: string;
  onClose: () => void;
  onDone: () => void;
}) {
  const t = useT();
  const [input, setInput] = useState("");
  const [output, setOutput] = useState("");
  const [refused, setRefused] = useState(false);
  const [saving, whileSaving] = useBusy();
  const save = async (event: FormEvent) => {
    event.preventDefault();
    try {
      await api.call("office.price", {
        params: { service },
        body: { model, input, output },
      });
      onDone();
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    }
  };
  const field = (name: string, label: string, value: string, set: (v: string) => void) => (
    <label>
      {label}
      <input
        className={styles.field}
        name={name}
        inputMode="decimal"
        autoComplete="off"
        value={value}
        onChange={(e) => set(e.target.value)}
      />
    </label>
  );
  return (
    <Opened title={t("ai.price.title", { model })} onClose={onClose}>
      <form
        className={styles.form}
        onSubmit={(event) => void whileSaving(() => save(event))}
        data-price={model}
      >
        <p>{t("ai.price.line")}</p>
        {field("input", t("ai.price.input"), input, setInput)}
        {field("output", t("ai.price.output"), output, setOutput)}
        {refused && <p role="alert">{t("change.refused")}</p>}
        <Button type="submit" kind="act" busy={saving}>
          {t("change.save")}
        </Button>
      </form>
    </Opened>
  );
}

const ADDABLE = [
  {
    key: "anthropic",
    names: ["Anthropic"],
    sheet: "add_key_anthropic",
    act: "ai.add.connect",
  },
  {
    key: "openai",
    names: ["OpenAI"],
    sheet: "add_key_openai",
    act: "ai.add.connect",
  },
  {
    key: "openrouter",
    names: ["OpenRouter"],
    sheet: "add_openrouter",
    act: "ai.add.sign_in",
  },
  {
    key: "here",
    names: ["LM Studio", "Ollama"],
    sheet: "add_here",
    act: "ai.add.look",
  },
] as const;

/** Add an AI service: the four ways, each with what it costs and where the text goes. */
function AddList({
  services,
  open,
  onClose,
}: {
  services: AiService[];
  open: (sheet: AiSheet) => void;
  onClose: () => void;
}) {
  const t = useT();
  const has = (names: readonly string[]) =>
    services.some((s) => names.some((n) => s.name === n || s.name.startsWith(`${n} `)));
  return (
    <Opened title={t("ai.add")} onClose={onClose}>
      <div className={styles.form} data-add="service">
        <p>{t("ai.add.line")}</p>
        <Group>
          {ADDABLE.map((a) => (
            <Row
              key={a.key}
              testId={`add-${a.key}`}
              title={t(`ai.add.${a.key}.name`)}
              line={t(`ai.add.${a.key}.why`)}
              state="fine"
              stateText={a.key !== "openrouter" && has(a.names) ? t("ai.add.connected") : undefined}
              act={
                (a.key === "openrouter" || !has(a.names)) && (
                  <Button kind="act" onClick={() => open({ ai: a.sheet })}>
                    {t(a.act)}
                  </Button>
                )
              }
            />
          ))}
        </Group>
      </div>
    </Opened>
  );
}

/** Sign in with OpenRouter (CON-017): its page opens in a new tab and comes back to Connections
 * there; this sheet waits for the new service. A code OpenRouter shows can be pasted instead. */
function AddOpenRouter({
  services,
  open,
  onClose,
  onAdded,
}: {
  services: AiService[];
  open: (sheet: AiSheet) => void;
  onClose: () => void;
  onAdded: (id: string) => void;
}) {
  const t = useT();
  const [known] = useState(() => new Set(services.map((s) => s.id)));
  const [waiting, setWaiting] = useState(false);
  const [code, setCode] = useState("");
  const [refused, setRefused] = useState(false);
  useEffect(() => {
    if (!waiting) return;
    const timer = window.setInterval(() => {
      void api.call("office.connections").then((c) => {
        const made = c.services.find((s) => s.how === "sign_in" && !known.has(s.id));
        if (made) onAdded(made.id);
      });
    }, 2000);
    return () => window.clearInterval(timer);
  }, [waiting, known, onAdded]);
  const start = async () => {
    setRefused(false);
    const page = window.open("", "_blank");
    try {
      const { url } = await api.call("office.sign_in");
      if (page) page.location.href = url;
      else window.open(url, "_blank", "noopener");
      setWaiting(true);
    } catch (error) {
      page?.close();
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    }
  };
  const [saving, whileSaving] = useBusy();
  const paste = async (event: FormEvent) => {
    event.preventDefault();
    setRefused(false);
    try {
      const added = await api.call("office.sign_in_code", { body: { code } });
      onAdded(added.id);
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    }
  };
  return (
    <Opened title={t("ai.add.openrouter.title")} onClose={onClose}>
      <div className={styles.form} data-add-service="openrouter">
        {waiting ? (
          <>
            <p role="status">{t("ai.add.openrouter.waiting")}</p>
            <p>{t("ai.add.openrouter.waiting_line")}</p>
            <form className={styles.form} onSubmit={(event) => void whileSaving(() => paste(event))}>
              <label>
                {t("ai.add.openrouter.code")}
                <input
                  className={styles.field}
                  name="code"
                  autoComplete="off"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                />
              </label>
              <Button type="submit" kind="plain" disabled={!code.trim()} busy={saving}>
                {t("ai.add.openrouter.use_code")}
              </Button>
            </form>
            <Button kind="plain" onClick={() => setWaiting(false)}>
              {t("ai.add.cancel")}
            </Button>
          </>
        ) : (
          <>
            <p>{t("ai.add.openrouter.why")}</p>
            <p>{t("ai.add.openrouter.line")}</p>
            <div className={styles.links}>
              <Button kind="act" onClick={() => void start()}>
                {t("ai.add.openrouter.sign_in")}
              </Button>
              <Button kind="plain" onClick={() => open({ ai: "add" })}>
                {t("ai.add.back")}
              </Button>
            </div>
          </>
        )}
        {refused && <p role="alert">{t("ai.add.openrouter.refused")}</p>}
      </div>
    </Opened>
  );
}

/** Look for LM Studio or Ollama on this computer (CON-013). */
function AddHere({
  open,
  onClose,
  onAdded,
}: {
  open: (sheet: AiSheet) => void;
  onClose: () => void;
  onAdded: (id: string) => void;
}) {
  const t = useT();
  const [busy, setBusy] = useState(false);
  const [missing, setMissing] = useState(false);
  const look = async () => {
    setBusy(true);
    setMissing(false);
    for (const service of ["lm_studio", "ollama"] as const) {
      try {
        const added = await api.call("office.add_service", {
          body: { service },
        });
        setBusy(false);
        onAdded(added.id);
        return;
      } catch (error) {
        if (!(error instanceof ApiError)) throw error;
      }
    }
    setBusy(false);
    setMissing(true);
  };
  return (
    <Opened title={t("ai.add.here.title")} onClose={onClose}>
      <div className={styles.form} data-add-service="here">
        {busy ? (
          <p role="status">{t("ai.add.here.looking")}</p>
        ) : (
          <>
            <p>{t("ai.add.here.why")}</p>
            <p>{t("ai.add.here.line")}</p>
            <div className={styles.links}>
              <Button kind="act" onClick={() => void look()}>
                {t("ai.add.look")}
              </Button>
              <Button kind="plain" onClick={() => open({ ai: "add" })}>
                {t("ai.add.back")}
              </Button>
            </div>
          </>
        )}
        {missing && <p role="alert">{t("ai.add.here.missing")}</p>}
      </div>
    </Opened>
  );
}
