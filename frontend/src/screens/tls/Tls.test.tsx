import { render, screen } from "@testing-library/react";
import { TestApp } from "../../app/App";
import { spec } from "../../test/spec";

spec(["CTR-004.c"], "the certificate screen shows the fingerprint and both downloads", async () => {
  render(<TestApp at="/tls" />);
  expect(await screen.findByText(/AB:CD:EF:01/)).toBeTruthy();
  expect(screen.getByRole("link", { name: "autodo-ca.pem" }).getAttribute("href")).toBe("/tls/autodo-ca.pem");
  expect(screen.getByRole("link", { name: "autodo-ca.crt" }).getAttribute("href")).toBe("/tls/autodo-ca.crt");
});
