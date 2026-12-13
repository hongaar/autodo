/**
 * Passkeys in the browser (USR-010, USR-004.d): WebAuthn options come from autodo in their JSON form, with the PRF
 * extension. The PRF output is what unlocks the vault, so a passkey without it is refused by autodo (no_prf).
 */

type Json = Record<string, unknown>;

export interface Answered {
  /** The browser's answer in its JSON form, without the PRF output. */
  credential: Json;
  /** The PRF output, base64url; empty when the authenticator gave none. */
  prf: string;
}

/** The browser can make and use passkeys at all; without it the login opens on name and password (CFG-021). */
export function passkeysWork(): boolean {
  return (
    typeof window.PublicKeyCredential === "function" && typeof navigator.credentials?.create === "function"
  );
}

function bytes(text: string): ArrayBuffer {
  const plain = atob(text.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - (text.length % 4)) % 4));
  const out = new Uint8Array(plain.length);
  for (let i = 0; i < plain.length; i++) out[i] = plain.charCodeAt(i);
  return out.buffer;
}

function text(buffer: ArrayBuffer | ArrayBufferView): string {
  const view =
    buffer instanceof ArrayBuffer
      ? new Uint8Array(buffer)
      : new Uint8Array(buffer.buffer, buffer.byteOffset, buffer.byteLength);
  let plain = "";
  for (const b of view) plain += String.fromCharCode(b);
  return btoa(plain).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

interface Descriptor {
  id: string;
  type: string;
  transports?: string[];
}

function descriptors(list: unknown): PublicKeyCredentialDescriptor[] {
  return ((list as Descriptor[] | undefined) ?? []).map((d) => ({
    id: bytes(d.id),
    type: "public-key",
    transports: d.transports as AuthenticatorTransport[] | undefined,
  }));
}

interface PrfJson {
  eval?: { first: string };
  evalByCredential?: Record<string, { first: string }>;
}

function prfIn(extensions: unknown) {
  const prf = (extensions as { prf?: PrfJson } | undefined)?.prf;
  if (!prf) return undefined;
  return {
    eval: prf.eval ? { first: bytes(prf.eval.first) } : undefined,
    evalByCredential: prf.evalByCredential
      ? Object.fromEntries(
          Object.entries(prf.evalByCredential).map(([k, v]) => [k, { first: bytes(v.first) }]),
        )
      : undefined,
  };
}

function creation(options: Json): PublicKeyCredentialCreationOptions {
  const user = options.user as { id: string; name: string; displayName: string };
  return {
    ...(options as unknown as PublicKeyCredentialCreationOptions),
    challenge: bytes(options.challenge as string),
    user: { ...user, id: bytes(user.id) },
    excludeCredentials: descriptors(options.excludeCredentials),
    extensions: { prf: prfIn(options.extensions) } as AuthenticationExtensionsClientInputs,
  };
}

function request(options: Json): PublicKeyCredentialRequestOptions {
  return {
    ...(options as unknown as PublicKeyCredentialRequestOptions),
    challenge: bytes(options.challenge as string),
    allowCredentials: descriptors(options.allowCredentials),
    extensions: { prf: prfIn(options.extensions) } as AuthenticationExtensionsClientInputs,
  };
}

interface PrfResults {
  enabled?: boolean;
  results?: { first?: ArrayBuffer | ArrayBufferView };
}

function prfOut(credential: PublicKeyCredential): PrfResults {
  return ((credential.getClientExtensionResults() as { prf?: PrfResults }).prf ?? {}) as PrfResults;
}

function asJson(credential: PublicKeyCredential): Json {
  const response = credential.response as AuthenticatorAttestationResponse & AuthenticatorAssertionResponse;
  const answer: Json = { clientDataJSON: text(response.clientDataJSON) };
  if ("attestationObject" in response && response.attestationObject) {
    answer.attestationObject = text(response.attestationObject);
    answer.transports = response.getTransports?.() ?? [];
  } else {
    answer.authenticatorData = text(response.authenticatorData);
    answer.signature = text(response.signature);
    if (response.userHandle) answer.userHandle = text(response.userHandle);
  }
  return {
    id: credential.id,
    rawId: text(credential.rawId),
    type: credential.type,
    response: answer,
    clientExtensionResults: {},
    authenticatorAttachment: credential.authenticatorAttachment ?? undefined,
  };
}

/** Make a passkey with the options autodo gave; where the browser only says PRF is on, ask it once for the output. */
export async function createPasskey(options: Json): Promise<Answered> {
  const publicKey = creation(options);
  const made = (await navigator.credentials.create({ publicKey })) as PublicKeyCredential | null;
  if (!made) throw new Error("cancelled");
  const found = prfOut(made);
  let first = found.results?.first;
  const salt = publicKey.extensions as { prf?: { eval?: { first: ArrayBuffer } } };
  if (!first && found.enabled && salt.prf?.eval) {
    const again = (await navigator.credentials.get({
      publicKey: {
        challenge: crypto.getRandomValues(new Uint8Array(32)),
        rpId: (options.rp as { id: string }).id,
        allowCredentials: [{ id: made.rawId, type: "public-key" }],
        userVerification: "required",
        extensions: { prf: { eval: salt.prf.eval } } as AuthenticationExtensionsClientInputs,
      },
    })) as PublicKeyCredential | null;
    first = again ? prfOut(again).results?.first : undefined;
  }
  return { credential: asJson(made), prf: first ? text(first) : "" };
}

/** Log in with a passkey the browser picks: the passkey carries the user, so nothing is typed (USR-004.d). */
export async function pickPasskey(options: Json): Promise<Answered> {
  const used = (await navigator.credentials.get({
    publicKey: request(options),
  })) as PublicKeyCredential | null;
  if (!used) throw new Error("cancelled");
  const first = prfOut(used).results?.first;
  return { credential: asJson(used), prf: first ? text(first) : "" };
}

/** A name for a new passkey that says which device holds it; the user sees it in My profile. */
export function deviceLabel(agent: string = navigator.userAgent): string {
  const found = [
    [/iPhone|iPad/, "iPhone or iPad"],
    [/Android/, "Android"],
    [/Mac OS X|Macintosh/, "Mac"],
    [/Windows/, "Windows"],
    [/Linux|CrOS/, "Linux"],
  ] as const;
  return found.find(([pattern]) => pattern.test(agent))?.[1] ?? "This device";
}

const OFFERED = "autodo.passkey-offered";

/** The offer after a password login comes once per browser (CFG-031.a). */
export function offeredHere(): boolean {
  try {
    return window.localStorage.getItem(OFFERED) === "yes";
  } catch {
    return true;
  }
}

export function markOffered(): void {
  try {
    window.localStorage.setItem(OFFERED, "yes");
  } catch {
    // A browser that keeps nothing simply isn't offered again in this tab.
  }
}
