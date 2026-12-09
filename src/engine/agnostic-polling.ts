/** Provider-neutral polling policy primitives for BDFS.
 * Pure planning functions only: no timers, network access, or system mutation.
 */
export type PollStatus = "never" | "due" | "in_progress" | "succeeded" | "failed" | "paused" | "exhausted";

export interface PollPolicy {
  intervalMs: number;
  minIntervalMs: number;
  maxIntervalMs: number;
  maxFailures: number;
  backoffFactor: number;
}

export interface PollState {
  lastAttemptAt?: number;
  consecutiveFailures: number;
  paused: boolean;
}

export function validatePollPolicy(policy: PollPolicy): void {
  if (!Number.isFinite(policy.intervalMs) || policy.intervalMs < 1 ||
      !Number.isFinite(policy.minIntervalMs) || policy.minIntervalMs < 1 ||
      policy.maxIntervalMs < policy.minIntervalMs ||
      policy.intervalMs < policy.minIntervalMs ||
      policy.intervalMs > policy.maxIntervalMs ||
      !Number.isInteger(policy.maxFailures) || policy.maxFailures < 0 ||
      !Number.isFinite(policy.backoffFactor) || policy.backoffFactor < 1) {
    throw new Error("invalid polling policy");
  }
}

export function nextPollDelayMs(policy: PollPolicy, state: PollState): number {
  validatePollPolicy(policy);
  if (state.paused) return 0;
  const failures = Math.max(0, state.consecutiveFailures);
  const delay = policy.intervalMs * Math.pow(policy.backoffFactor, failures);
  return Math.min(policy.maxIntervalMs, Math.max(policy.minIntervalMs, delay));
}

export function nextPollAt(policy: PollPolicy, state: PollState): number | null {
  if (state.paused) return null;
  if (state.lastAttemptAt === undefined) return Date.now();
  if (!Number.isFinite(state.lastAttemptAt)) throw new Error("invalid lastAttemptAt");
  return state.lastAttemptAt + nextPollDelayMs(policy, state);
}

export function isPollDue(policy: PollPolicy, state: PollState, nowMs = Date.now()): boolean {
  if (!Number.isFinite(nowMs)) throw new Error("invalid current time");
  const deadline = nextPollAt(policy, state);
  return deadline !== null && nowMs >= deadline;
}
