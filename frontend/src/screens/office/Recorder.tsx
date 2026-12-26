import { useState } from "react";
import { ApiError } from "../../app/api";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { CallText } from "../../ui/CallText";
import { Opened } from "../../ui/Opened";
import { useBusy } from "../../ui/useBusy";
import type { HiddenValue, HidingView, RecordedCallView, RecorderView } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, TextButton, useFormat } from "./parts";

/** How many recorded calls show before "Show the ones before these" (CFG-046). */
const FIRST = 10;

/** A task's name in words; an unknown one is "Another task". */
export function useTask() {
  const t = useT();
  return (code: string) => {
    const key = `workload.${code}`;
    const said = t(key);
    return said === key ? t("workload.other") : said;
  };
}

/** Look inside AI calls (CFG-046): turn the recorder on, stop it, and open one of the calls. */
export function Recorder({ recorder, reload }: { recorder: RecorderView | null; reload: () => void }) {
  const t = useT();
  const f = useFormat();
  const task = useTask();
  const [open, setOpen] = useState<string | null>(null);
  const [all, setAll] = useState(false);
  const [stopping, whileStopping] = useBusy();
  const [failed, setFailed] = useState(false);
  const stop = async () => {
    try {
      await api.call("office.stop_recording");
      setFailed(false);
      setAll(false);
      reload();
    } catch {
      setFailed(true);
    }
  };
  const calls = recorder?.calls ?? [];
  const before = calls.length - FIRST;
  return (
    <>
      <Group name={t("recorder")}>
        {recorder ? (
          <>
            <Row
              testId="recorder"
              title={t("recorder.on")}
              line={t("recorder.on.line", {
                who: recorder.by,
                day: f.day(recorder.until),
                time: f.time(recorder.until),
              })}
              stateText={t("privacy.on")}
              links={
                <TextButton busy={stopping} onClick={() => void whileStopping(stop)}>
                  {t("recorder.stop")}
                </TextButton>
              }
            >
              {failed && <p role="alert">{t("recorder.failed")}</p>}
            </Row>
            {calls.length === 0 && <Row testId="no-calls" title={t("recorder.none")} />}
            {(all ? calls : calls.slice(0, FIRST)).map((c) => (
              <Row
                key={c.id}
                testId={`call-${c.id}`}
                title={task(c.workload)}
                meta={[
                  `${f.day(c.at)} ${f.time(c.at)}`,
                  c.sure === null ? "" : t("call.sure", { sure: c.sure }),
                ]
                  .filter(Boolean)
                  .join(" · ")}
                state={c.problem ? "needs_you" : undefined}
                stateText={c.problem ? t("call.not_usable") : undefined}
                links={
                  <TextButton
                    aria-label={t("call.open_name", { task: task(c.workload), time: f.time(c.at) })}
                    onClick={() => setOpen(c.id)}
                  >
                    {t("call.open")}
                  </TextButton>
                }
              />
            ))}
            {!all && before > 0 && (
              <Row
                testId="more-calls"
                title={
                  <TextButton onClick={() => setAll(true)}>
                    {t("recorder.more", { count: before })}
                  </TextButton>
                }
              />
            )}
          </>
        ) : (
          <Row
            testId="recorder"
            title={t("recorder.off")}
            line={t("recorder.off.line")}
            act={
              <Button kind="open" onClick={() => setOpen("record")}>
                {t("recorder.start")}
              </Button>
            }
          />
        )}
      </Group>
      {open === "record" && (
        <RecordSheet
          onClose={() => setOpen(null)}
          onDone={() => {
            setOpen(null);
            reload();
          }}
        />
      )}
      {open !== null && open !== "record" && <CallSheet id={open} onClose={() => setOpen(null)} />}
    </>
  );
}

function RecordSheet({ onClose, onDone }: { onClose: () => void; onDone: () => void }) {
  const t = useT();
  const [busy, whileBusy] = useBusy();
  const [failed, setFailed] = useState(false);
  const start = async () => {
    try {
      await api.call("office.record");
      onDone();
    } catch {
      setFailed(true);
    }
  };
  return (
    <Opened title={t("recorder.off")} onClose={onClose}>
      <div className={styles.form} data-record-sheet>
        <p>{t("recorder.ask.what")}</p>
        <p>{t("recorder.ask.where")}</p>
        <p>{t("recorder.ask.who")}</p>
        {failed && <p role="alert">{t("recorder.failed")}</p>}
        <div className={styles.links}>
          <Button kind="act" busy={busy} onClick={() => void whileBusy(start)}>
            {t("recorder.confirm")}
          </Button>
          <TextButton onClick={onClose}>{t("recorder.cancel")}</TextButton>
        </div>
      </div>
    </Opened>
  );
}

/** One recorded call (CFG-047): what was sent, what came back and what was hidden. */
function CallSheet({ id, onClose }: { id: string; onClose: () => void }) {
  const t = useT();
  const task = useTask();
  const answer = useAnswer(() => api.call("office.recorded", { params: { call: id } }), [id]);
  const call = answer.data;
  return (
    <Opened title={call ? task(call.workload) : t("call.title")} onClose={onClose} reading>
      {answer.error && (
        <p role="alert">{t(answer.error.status === 404 ? "call.gone" : "error.unreachable")}</p>
      )}
      {call && <CallParts call={call} />}
    </Opened>
  );
}

function CallParts({ call }: { call: RecordedCallView }) {
  const t = useT();
  const f = useFormat();
  const [instructions, setInstructions] = useState(false);
  const [thinking, setThinking] = useState(false);
  const [shown, setShown] = useState<ReadonlySet<string>>(new Set());
  const [tried, setTried] = useState<HidingView | null>(null);
  const [refused, setRefused] = useState("");
  const [trying, whileTrying] = useBusy();
  const flip = (placeholder: string) => {
    const next = new Set(shown);
    if (!next.delete(placeholder)) next.add(placeholder);
    setShown(next);
  };
  const tryIt = async () => {
    try {
      setTried(await api.call("office.try_hiding", { params: { call: call.id } }));
      setRefused("");
    } catch (error) {
      const status = error instanceof ApiError ? error.status : 0;
      setRefused(t(status === 404 ? "call.gone" : status === 503 ? "call.try.failed" : "error.unreachable"));
    }
  };
  const sent = tried ?? call;
  const hides = call.online || tried !== null;
  const text = (content: string, hidden: HiddenValue[]) => (
    <CallText text={content} hidden={hidden} shown={shown} onFlip={flip} />
  );
  return (
    <div className={styles.form} data-call={call.id}>
      <p>
        {t(call.online ? "call.with.online" : "call.with.here", {
          day: f.day(call.at),
          time: f.time(call.at),
          model: call.model,
          service: call.service,
        })}
      </p>
      <p className={styles.meta} data-call-facts>
        {[
          f.seconds(call.duration_ms),
          t("call.tokens", { in: f.count(call.tokens_in), out: f.count(call.tokens_out) }),
          call.online ? f.smallMoney(call.cost_micro, call.currency) : "",
          call.sure === null ? "" : t("call.sure", { sure: call.sure }),
        ]
          .filter(Boolean)
          .join(" · ")}
      </p>
      {call.left_out ? (
        <p data-left-out>{t("call.left_out")}</p>
      ) : (
        <>
          <Group name={t(tried ? "call.sent.tried" : "call.sent")}>
            <Row
              testId="instructions"
              title={t("call.instructions")}
              links={
                <TextButton aria-expanded={instructions} onClick={() => setInstructions(!instructions)}>
                  {t(instructions ? "office.close" : "call.instructions.show")}
                </TextButton>
              }
            >
              {instructions && text(sent.instructions, sent.hidden)}
            </Row>
            <Row
              testId="input"
              title={t("call.input")}
              line={sent.hidden.length > 0 ? t("call.input.line") : undefined}
            >
              {text(sent.input, sent.hidden)}
            </Row>
            {!call.online && (
              <Row
                testId="hiding"
                title={t(tried ? "call.tried" : "call.local")}
                links={
                  tried ? (
                    <TextButton onClick={() => setTried(null)}>{t("call.try.back")}</TextButton>
                  ) : (
                    <TextButton busy={trying} onClick={() => void whileTrying(tryIt)}>
                      {t("call.try")}
                    </TextButton>
                  )
                }
              >
                {refused && <p role="alert">{refused}</p>}
              </Row>
            )}
          </Group>
          <Group name={t("call.back")}>
            {call.problem && <Row testId="problem" title={t(`call.problem.${call.problem}`)} />}
            {call.answer && (
              <Row testId="answer" title={t("call.answer")}>
                {text(call.answer, call.hidden)}
              </Row>
            )}
            {call.thinking && (
              <Row
                testId="thinking"
                title={t("call.thinking")}
                links={
                  <TextButton aria-expanded={thinking} onClick={() => setThinking(!thinking)}>
                    {t(thinking ? "office.close" : "call.thinking.show")}
                  </TextButton>
                }
              >
                {thinking && text(call.thinking, call.hidden)}
              </Row>
            )}
          </Group>
          {hides && (
            <Group name={t("call.hidden")}>
              {sent.hidden.length === 0 && <Row testId="none-hidden" title={t("call.hidden.none")} />}
              {sent.hidden.map((h) => (
                <Row
                  key={h.placeholder}
                  testId={`hidden-${h.placeholder}`}
                  title={h.value}
                  line={t("call.hidden.as", { placeholder: h.placeholder })}
                  meta={t(`call.hidden.by.${h.by}`)}
                />
              ))}
            </Group>
          )}
          {hides && <p className={styles.foot}>{t("call.hidden.missed")}</p>}
        </>
      )}
    </div>
  );
}
