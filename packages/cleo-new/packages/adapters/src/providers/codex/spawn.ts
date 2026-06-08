/**
 * Codex CLI Spawn Provider
 *
 * Implements `AdapterSpawnProvider` for the OpenAI Codex CLI (`codex` binary).
 *
 * The `codex` binary is the OpenAI Codex CLI agent, available at:
 * https://github.com/openai/codex
 *
 * Invocation: `codex --full-auto <prompt-file>`
 *
 * The provider uses `--full-auto` (non-interactive, auto-approve all actions)
 * which is the headless equivalent of the Claude Code `--dangerously-skip-permissions`
 * flag. Processes run detached and are tracked by PID for listing and termination.
 *
 * Auto-retry: when Codex exits with a non-zero code (e.g., SIGKILL/137 from OOM),
 * the provider automatically re-spawns up to `MAX_RETRIES` times with exponential
 * backoff. Clean exits (code 0) and explicit SIGTERM (code 143) are not retried.
 *
 * If the `codex` binary is not found, `canSpawn()` returns `false` with a
 * graceful error — no crash.
 *
 * @remarks
 * As of 2026, the Codex CLI is the successor to the original OpenAI Codex
 * playground. It reads prompts from stdin or file arguments and emits output
 * to stdout. The `--full-auto` flag suppresses interactive approval prompts.
 * Install: `npm install -g @openai/codex` or see the GitHub repo above.
 *
 * @task T648
 */

import { exec, spawn as nodeSpawn } from 'node:child_process';
import { unlink, writeFile } from 'node:fs/promises';
import { promisify } from 'node:util';
import type { AdapterSpawnProvider, SpawnContext, SpawnResult } from '@cleocode/contracts';
import { getErrorMessage } from '@cleocode/contracts';

const execAsync = promisify(exec);

const MAX_RETRIES = 3;
const RETRY_BASE_DELAY_MS = 5000;



/** Exit code that indicates explicit SIGTERM. */
const EXIT_SIGTERM = 143;

/** Internal tracking entry for a spawned process. */
interface TrackedProcess {
  pid: number;
  taskId: string;
  startTime: string;
  retries: number;
  promptFile: string;
  workingDirectory?: string;
}

/**
 * Spawn provider for the OpenAI Codex CLI.
 *
 * Spawns detached Codex CLI processes for subagent execution. Each spawn
 * writes its prompt to a temporary file, then runs
 * `codex --full-auto <tmpFile>` as a detached, unref'd child process.
 *
 * @remarks
 * `canSpawn()` returns `false` (with no crash) when the `codex` binary is
 * not found in PATH. Install instructions are emitted via `console.warn`
 * once to help operators discover the binary is missing.
 *
 * Processes are tracked by instance ID in an in-memory map and verified
 * via `kill(pid, 0)` liveness checks.
 *
 * @task T648
 */
export class CodexSpawnProvider implements AdapterSpawnProvider {
  /** Map of instance IDs to tracked process info. */
  /** Map of exit codes that should NOT be retried (clean exit codes). */
  private readonly noRetryExitCodes = new Set([0, EXIT_SIGTERM]);

  /** Map of instance IDs to tracked process info. */
  private processMap = new Map<string, TrackedProcess>();

  /**
   * Check if the Codex CLI is available in PATH.
   *
   * @returns `true` if `codex` is found via `which`
   */
  async canSpawn(): Promise<boolean> {
    try {
      await execAsync('which codex');
      return true;
    } catch {
      console.warn(
        '[CodexSpawnProvider] codex CLI not found. ' +
          'Install: npm install -g @openai/codex  ' +
          'Docs: https://github.com/openai/codex',
      );
      return false;
    }
  }

  /**
   * Spawn a subagent via the Codex CLI.
   *
   * Writes the prompt to a temporary file and spawns a detached Codex
   * process. The process runs independently of the parent.
   *
   * @param context - Spawn context with taskId, prompt, and options
   * @returns Spawn result with instance ID and status
   */
  async spawn(context: SpawnContext): Promise<SpawnResult> {
    const instanceId = `codex-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
    const startTime = new Date().toISOString();
    let tmpFile: string | undefined;

    try {
      // Enrich prompt with CANT bundle, memory bridge, and mental model.
      // Best-effort: if CANT context is unavailable, the raw prompt is used.
      let enrichedPrompt = context.prompt;
      try {
        const { buildCantEnrichedPrompt } = await import('../../cant-context.js');
        enrichedPrompt = await buildCantEnrichedPrompt({
          projectDir: context.workingDirectory ?? process.cwd(),
          basePrompt: context.prompt,
          agentName: (context.options?.agentName as string) ?? undefined,
        });
      } catch {
        // CANT enrichment unavailable — use raw prompt
      }

      tmpFile = `/tmp/codex-spawn-${instanceId}.txt`;
      await writeFile(tmpFile, enrichedPrompt, 'utf-8');

      // --full-auto: non-interactive batch mode (auto-approve all actions)
      const args = ['--full-auto', tmpFile];
      const spawnOpts: Parameters<typeof nodeSpawn>[2] = {
        detached: true,
        stdio: 'ignore',
      };

      if (context.workingDirectory) {
        spawnOpts.cwd = context.workingDirectory;
      }

      const child = nodeSpawn('codex', args, spawnOpts);
      child.unref();

      if (child.pid) {
        this.processMap.set(instanceId, {
          pid: child.pid,
          taskId: context.taskId,
          startTime,
          retries: 0,
          promptFile: tmpFile,
          workingDirectory: context.workingDirectory,
        });
      }

      const capturedTmpFile = tmpFile;
      const capturedWorkingDir = context.workingDirectory;
      child.on('exit', async (code: number | null) => {
        const tracked = this.processMap.get(instanceId);
        if (!tracked) return;

        // Clean exit (0) or explicit SIGTERM (143) — no retry
        // SIGKILL (137), crashes, other non-zero codes trigger retry
        if (code === 0 || (code !== null && this.noRetryExitCodes.has(code))) {
          this.processMap.delete(instanceId);
          try {
            await unlink(capturedTmpFile);
          } catch {
            // Ignore cleanup errors
          }
          return;
        }

        // Unexpected exit — retry if under limit
        if (tracked.retries < MAX_RETRIES) {
          tracked.retries++;
          const delay = RETRY_BASE_DELAY_MS * Math.pow(2, tracked.retries - 1);
          console.warn(
            `[CodexSpawnProvider] Codex exited with code ${code} (retry ${tracked.retries}/${MAX_RETRIES} in ${delay}ms)`,
          );

          await new Promise((resolve) => setTimeout(resolve, delay));

          try {
            const retryChild = nodeSpawn('codex', ['--full-auto', capturedTmpFile], {
              detached: true,
              stdio: 'ignore',
              cwd: capturedWorkingDir,
            });
            retryChild.unref();

          if (retryChild.pid) {
            tracked.pid = retryChild.pid;
            tracked.startTime = new Date().toISOString();

            const handleRetryExit = async (retryCode: number | null) => {
              if (retryCode === 0 || (retryCode !== null && this.noRetryExitCodes.has(retryCode)) || tracked.retries >= MAX_RETRIES) {
                this.processMap.delete(instanceId);
                try {
                  await unlink(capturedTmpFile);
                } catch {
                  // Ignore cleanup errors
                }
                return;
              }
              // Retry again with backoff (if still under limit)
              if (retryCode !== null && tracked.retries < MAX_RETRIES) {
                tracked.retries++;
                const nextDelay = RETRY_BASE_DELAY_MS * Math.pow(2, tracked.retries - 1);
                console.warn(
                  `[CodexSpawnProvider] Codex retry ${tracked.retries} exited with code ${retryCode} (next retry in ${nextDelay}ms)`,
                );

                setTimeout(async () => {
                  try {
                    const nextChild = nodeSpawn('codex', ['--full-auto', capturedTmpFile], {
                      detached: true,
                      stdio: 'ignore',
                      cwd: capturedWorkingDir,
                    });
                    nextChild.unref();
                    if (nextChild.pid) {
                      tracked.pid = nextChild.pid;
                      tracked.startTime = new Date().toISOString();
                      nextChild.on('exit', handleRetryExit);
                    } else {
                      this.processMap.delete(instanceId);
                      await unlink(capturedTmpFile).catch(() => {});
                    }
                  } catch {
                    this.processMap.delete(instanceId);
                    await unlink(capturedTmpFile).catch(() => {});
                  }
                }, nextDelay);
              } else {
                this.processMap.delete(instanceId);
                await unlink(capturedTmpFile).catch(() => {});
              }
            };

            retryChild.on('exit', handleRetryExit);
            } else {
              this.processMap.delete(instanceId);
              await unlink(capturedTmpFile).catch(() => {});
            }
          } catch {
            this.processMap.delete(instanceId);
            await unlink(capturedTmpFile).catch(() => {});
          }
        } else {
          console.error(
            `[CodexSpawnProvider] Max retries (${MAX_RETRIES}) reached for ${instanceId} — giving up`,
          );
          this.processMap.delete(instanceId);
          try {
            await unlink(capturedTmpFile);
          } catch {
            // Ignore cleanup errors
          }
        }
      });

      return {
        instanceId,
        taskId: context.taskId,
        providerId: 'codex',
        status: 'running',
        startTime,
      };
    } catch (error) {
      console.error(`[CodexSpawnProvider] Failed to spawn: ${getErrorMessage(error)}`);

      if (tmpFile) {
        try {
          await unlink(tmpFile);
        } catch {
          // Ignore cleanup errors
        }
      }

      return {
        instanceId,
        taskId: context.taskId,
        providerId: 'codex',
        status: 'failed',
        startTime,
        endTime: new Date().toISOString(),
        error: getErrorMessage(error),
      };
    }
  }

  /**
   * List currently running Codex subagent processes.
   *
   * Checks each tracked process via kill(pid, 0) to verify it is still alive.
   * Dead processes are automatically cleaned from the tracking map.
   *
   * @returns Array of spawn results for running processes
   */
  async listRunning(): Promise<SpawnResult[]> {
    const running: SpawnResult[] = [];

    for (const [instanceId, tracked] of this.processMap.entries()) {
      try {
        process.kill(tracked.pid, 0);
        running.push({
          instanceId,
          taskId: tracked.taskId,
          providerId: 'codex',
          status: 'running',
          startTime: tracked.startTime,
        });
      } catch {
        this.processMap.delete(instanceId);
      }
    }

    return running;
  }

  /**
   * Terminate a running spawn by instance ID.
   *
   * Sends SIGTERM to the tracked process. If the process is not found
   * or has already exited, this is a no-op.
   *
   * @param instanceId - ID of the spawn instance to terminate
   */
  async terminate(instanceId: string): Promise<void> {
    const tracked = this.processMap.get(instanceId);
    if (!tracked) return;

    try {
      process.kill(tracked.pid, 'SIGTERM');
    } catch {
      // Process may have already exited
    }
    this.processMap.delete(instanceId);
  }
}
