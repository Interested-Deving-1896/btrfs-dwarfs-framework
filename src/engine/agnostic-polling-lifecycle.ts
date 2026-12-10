/** Pure lifecycle/resume planning for the Agnostic Polling Engine.
 * No timers, persistence, network access, leases, or host mutation.
 */
import { nextPollDelayMs, validatePollPolicy, type PollPolicy } from "./agnostic-polling.js";

export type PollLifecycle = "paused" | "in_progress" | "exhausted" | "due" | "waiting";

export interface PollCheckpoint {
  targetId: string;
  consecutiveFailures: number;
  lastAttemptAt?: number;
  leaseExpiresAt?: number;
  cursor?: string;
  paused: boolean;
}

export interface PollPlan {
  targetId: string;
  lifecycle: PollLifecycle;
  dueAt: number | null;
  cursor?: string;
}

export function planPoll(policy: PollPolicy, checkpoint: PollCheckpoint, nowMs: number): PollPlan {
  validatePollPolicy(policy);
  if (!checkpoint.targetId || !Number.isInteger(checkpoint.consecutiveFailures) ||
      checkpoint.consecutiveFailures < 0 || !Number.isFinite(nowMs)) {
    throw new Error("invalid polling checkpoint or clock");
  }
  if (checkpoint.lastAttemptAt !== undefined && !Number.isFinite(checkpoint.lastAttemptAt)) {
    throw new Error("invalid lastAttemptAt");
  }
  if (checkpoint.paused) return { targetId: checkpoint.targetId, lifecycle: "paused", dueAt: null, cursor: checkpoint.cursor };
  if (checkpoint.leaseExpiresAt !== undefined) {
    if (!Number.isFinite(checkpoint.leaseExpiresAt)) throw new Error("invalid lease expiry");
    if (checkpoint.leaseExpiresAt > nowMs) {
      return { targetId: checkpoint.targetId, lifecycle: "in_progress", dueAt: checkpoint.leaseExpiresAt, cursor: checkpoint.cursor };
    }
  }
  if (policy.maxFailures > 0 && checkpoint.consecutiveFailures >= policy.maxFailures) {
    return { targetId: checkpoint.targetId, lifecycle: "exhausted", dueAt: null, cursor: checkpoint.cursor };
  }
  const dueAt = checkpoint.lastAttemptAt === undefined
    ? nowMs
    : checkpoint.lastAttemptAt + nextPollDelayMs(policy, {
        lastAttemptAt: checkpoint.lastAttemptAt,
        consecutiveFailures: checkpoint.consecutiveFailures,
        paused: false,
      });
  if (!Number.isFinite(dueAt)) throw new Error("invalid poll deadline");
  return { targetId: checkpoint.targetId, lifecycle: nowMs >= dueAt ? "due" : "waiting", dueAt, cursor: checkpoint.cursor };
}
