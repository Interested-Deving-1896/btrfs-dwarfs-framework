import { describe, expect, it } from "vitest";
import { planPoll, type PollCheckpoint } from "../src/engine/agnostic-polling-lifecycle.js";
import type { PollPolicy } from "../src/engine/agnostic-polling.js";

const policy: PollPolicy = { intervalMs: 60_000, minIntervalMs: 30_000, maxIntervalMs: 600_000, maxFailures: 8, backoffFactor: 2 };

describe("APE lifecycle planner", () => {
  const now = 1_800_000_000_000;
  it("plans an initial checkpoint as due", () => {
    const cp: PollCheckpoint = { targetId: "t1", consecutiveFailures: 0, paused: false, cursor: "opaque" };
    expect(planPoll(policy, cp, now).lifecycle).toBe("due");
  });
  it("respects active leases and expired leases", () => {
    expect(planPoll(policy, { targetId: "t1", consecutiveFailures: 0, paused: false, leaseExpiresAt: now + 10 }, now).lifecycle).toBe("in_progress");
    expect(planPoll(policy, { targetId: "t1", consecutiveFailures: 0, paused: false, leaseExpiresAt: now - 10 }, now).lifecycle).toBe("due");
  });
  it("handles pause and exhaustion", () => {
    expect(planPoll(policy, { targetId: "t1", consecutiveFailures: 0, paused: true }, now).lifecycle).toBe("paused");
    expect(planPoll(policy, { targetId: "t1", consecutiveFailures: 8, paused: false }, now).lifecycle).toBe("exhausted");
  });
  it("rejects malformed checkpoint values, including while paused", () => {
    expect(() => planPoll(policy, { targetId: "t1", consecutiveFailures: -1, paused: false }, now)).toThrow();
    expect(() => planPoll(policy, { targetId: "t1", consecutiveFailures: 0, paused: true, leaseExpiresAt: Number.NaN }, now)).toThrow();
    expect(() => planPoll(policy, { targetId: "t1", consecutiveFailures: 0, paused: false, cursor: 42 as unknown as string }, now)).toThrow();
  });
  it("retains opaque cursors and waits for the deadline", () => {
    const result = planPoll(policy, { targetId: "t1", consecutiveFailures: 0, paused: false, lastAttemptAt: now, cursor: "opaque" }, now + 1);
    expect(result.lifecycle).toBe("waiting");
    expect(result.cursor).toBe("opaque");
  });
});
