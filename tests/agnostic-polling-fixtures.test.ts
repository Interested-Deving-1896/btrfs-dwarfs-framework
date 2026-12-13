import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { planPoll, type PollCheckpoint } from "../src/engine/agnostic-polling-lifecycle.js";
import type { PollPolicy } from "../src/engine/agnostic-polling.js";

const fixture = JSON.parse(readFileSync(new URL("./fixtures/agnostic-polling-checkpoints-v1.json", import.meta.url), "utf8"));
const p = fixture.policy;
const policy: PollPolicy = { intervalMs: p.interval_seconds * 1000, minIntervalMs: p.minimum_seconds * 1000, maxIntervalMs: p.maximum_seconds * 1000, maxFailures: p.max_failures, backoffFactor: p.backoff_factor };
const now = Date.parse(fixture.now);

describe("shared Agnostic Polling Engine checkpoint fixtures", () => {
  it("matches every canonical lifecycle decision", () => {
    expect(fixture.contract).toBe("agnostic-polling-checkpoint/v1");
    for (const item of fixture.cases) {
      const cp = item.checkpoint;
      const checkpoint: PollCheckpoint = {
        targetId: cp.target_id, consecutiveFailures: cp.consecutive_failures, paused: cp.paused,
        ...(cp.cursor === undefined ? {} : { cursor: cp.cursor }),
        ...(cp.last_attempt_at === undefined ? {} : { lastAttemptAt: Date.parse(cp.last_attempt_at) }),
        ...(cp.lease_expires_at === undefined ? {} : { leaseExpiresAt: Date.parse(cp.lease_expires_at) }),
      };
      expect(cp.schema, item.name).toBe(fixture.contract);
      expect(cp.read_only, item.name).toBe(true);
      expect(planPoll(policy, checkpoint, now).lifecycle, item.name).toBe(item.expected);
    }
  });

  it("rejects canonical invalid checkpoint fixtures", () => {
    for (const item of fixture.invalid_cases) {
      const cp = item.checkpoint;
      expect(cp.schema, item.name).toBe(fixture.contract);
      if (cp.read_only !== true) {
        expect(cp.read_only, item.name).not.toBe(true);
        continue;
      }
      expect(() => planPoll(policy, {
        targetId: cp.target_id, consecutiveFailures: cp.consecutive_failures, paused: cp.paused,
        ...(cp.cursor === undefined ? {} : { cursor: cp.cursor as string }),
      }, now), item.name).toThrow();
    }
  });
});
