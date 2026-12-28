/**
 * The articles on autodo.now that explain a step the app can't take for you (site WWW-012).
 * The site build fails when one of these names an article or a step that doesn't exist (WWW-013).
 */
export const DOCS = {
  /** How to make the Tailscale key and allow Funnel (CAL-010, CAL-012). */
  tailscaleKey: "https://autodo.now/docs/calendar-feed#tailscale-key",
  /** Gmail's app password. */
  gmail: "https://autodo.now/docs/mail#gmail",
  /** Proton Mail through Proton Bridge. */
  protonBridge: "https://autodo.now/docs/mail#proton-bridge",
  /** Another mail server. */
  otherMail: "https://autodo.now/docs/mail#connect",
  /** Comparing and trusting a mail server's own certificate. */
  mailCertificate: "https://autodo.now/docs/mail#bridge-certificate",
  /** The one-time Enable Banking setup before the first bank. */
  bankSetup: "https://autodo.now/docs/banks#setup",
  /** Making a read-only Revolut Business key. */
  revolutKey: "https://autodo.now/docs/banks#revolut",
  /** Making a read-only Trading 212 key. */
  trading212Key: "https://autodo.now/docs/banks#trading212",
  /** Updating on a NAS, with the task that does it at night (REL-027). */
  nasUpdates: "https://autodo.now/docs/nas#nightly",
  /** Making a key at Anthropic or OpenAI. */
  aiKey: "https://autodo.now/docs/ai-models#key",
} as const;

/** A link to an article, opened outside the app. */
export const docsLink = { target: "_blank", rel: "noopener noreferrer" } as const;
