/** A browser with passkeys for component tests: `navigator.credentials` answers with synthetic bytes, with or
 * without a PRF output, and records what it was asked. */

export interface FakeAuthenticator {
  created: number;
  used: number;
  prf: boolean;
  /** Close the browser's sheet instead of answering, as a user who cancels. */
  cancel: boolean;
}

const bytes = (...values: number[]) => new Uint8Array(values).buffer;

function credential(kind: "create" | "get", prf: boolean) {
  const response =
    kind === "create"
      ? {
          clientDataJSON: bytes(1, 2, 3),
          attestationObject: bytes(4, 5, 6),
          getTransports: () => ["internal"],
        }
      : {
          clientDataJSON: bytes(1, 2, 3),
          authenticatorData: bytes(7, 8),
          signature: bytes(9),
          userHandle: bytes(10),
        };
  return {
    id: "Y3JlZA",
    rawId: bytes(99, 114, 101, 100),
    type: "public-key",
    authenticatorAttachment: "platform",
    response,
    getClientExtensionResults: () =>
      prf ? { prf: { enabled: true, results: { first: bytes(42, 42, 42) } } } : {},
  };
}

export function withPasskeys(prf = true): FakeAuthenticator {
  const fake: FakeAuthenticator = { created: 0, used: 0, prf, cancel: false };
  Object.defineProperty(window, "PublicKeyCredential", {
    configurable: true,
    value: function PublicKeyCredential() {},
  });
  Object.defineProperty(navigator, "credentials", {
    configurable: true,
    value: {
      create: async () => {
        if (fake.cancel) throw new DOMException("cancelled", "NotAllowedError");
        fake.created += 1;
        return credential("create", fake.prf);
      },
      get: async () => {
        if (fake.cancel) throw new DOMException("cancelled", "NotAllowedError");
        fake.used += 1;
        return credential("get", fake.prf);
      },
    },
  });
  return fake;
}

export function withoutPasskeys(): void {
  Reflect.deleteProperty(window, "PublicKeyCredential");
  Reflect.deleteProperty(navigator, "credentials");
}
