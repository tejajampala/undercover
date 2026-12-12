import { afterEach, expect, it, vi } from "vitest";
import { getJson, postJson } from "./api";
import { stubApi } from "./testing";

afterEach(() => {
  vi.unstubAllGlobals();
});

it("gets JSON", async () => {
  stubApi({ "/api/health": { status: "ok" } });
  expect(await getJson("/api/health")).toEqual({ status: "ok" });
});

it("raises the backend's message on an error", async () => {
  stubApi({});
  await expect(getJson("/api/missing")).rejects.toThrow("Not found");
});

it("posts JSON", async () => {
  const fetchMock = vi.fn().mockResolvedValue(new Response('{"ok":true}'));
  vi.stubGlobal("fetch", fetchMock);
  expect(await postJson("/api/thing", { a: 1 })).toEqual({ ok: true });
  expect(fetchMock).toHaveBeenCalledWith("/api/thing", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: '{"a":1}',
  });
});

it("falls back to the status text when the error has no detail", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue(
        new Response("{}", { status: 500, statusText: "Server Error" }),
      ),
  );
  await expect(getJson("/api/broken")).rejects.toThrow("Server Error");
});
