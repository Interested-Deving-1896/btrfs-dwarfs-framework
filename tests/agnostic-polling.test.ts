import { describe, expect, it } from "vitest";
import { isPollDue, nextPollAt, nextPollDelayMs, type PollPolicy, type PollState } from "../src/engine/agnostic-polling.js";

const policy: PollPolicy = { intervalMs: 60_000, minIntervalMs: 30_000, maxIntervalMs: 600_000, maxFailures: 8, backoffFactor: 2 };
const now = 1_800_000_000_000;

describe("APE deterministic policy", () => {
  it("uses the supplied clock for the initial poll", () => {
    const state: PollState = { consecutiveFailures: 0, paused: false };
    expect(nextPollAt(policy, state, now)).toBe(now);
    expect(isPollDue(policy, state, now)).toBe(true);
  });
  it("bounds exponential backoff and exhaustion", () => {
    expect(nextPollDelayMs(policy, { consecutiveFailures: 2, paused: false })).toBe(240_000);
    expect(nextPollDelayMs(policy, { consecutiveFailures: 8, paused: false })).toBe(600_000);
  });
  it("rejects invalid failure counts and clocks", () => {
    expect(() => nextPollDelayMs(policy, { consecutiveFailures: -1, paused: false })).toThrow();
    expect(() => nextPollAt(policy, { consecutiveFailures: 0, paused: false }, Number.NaN)).toThrow();
  });
  it("does not schedule paused sources", () => {
    expect(nextPollAt(policy, { consecutiveFailures: 0, paused: true }, now)).toBeNull();
  });
});
