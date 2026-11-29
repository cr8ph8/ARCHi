import { createBattle, replayCompletedPractice, resolveBattleRound } from "./battle-engine";
import type { BattleState } from "./battle-engine";

/** Presentation ticks are offsets from the start of each exchange. */
export interface BroadcastTiming {
  readonly roundTicks: number;
  readonly guardTick: number;
  readonly impactTick: number;
}

function scoreboard(state: BattleState) {
  return state.teams.map(team => ({
    teamId: team.id, active: team.activeQiMonId, spark: team.spark,
    cards: team.roster.map(card => ({ id: card.id, integrity: card.integrity })),
  }));
}

/** Revalidate sealed commands before deriving any audiovisual cues. */
export function buildBattleBroadcast(input: unknown, timing: BroadcastTiming) {
  const { roundTicks, guardTick, impactTick } = timing;
  if (![roundTicks, guardTick, impactTick].every(Number.isSafeInteger) ||
      guardTick < 1 || impactTick <= guardTick || roundTicks <= impactTick ||
      roundTicks > 1000000) throw new Error("Invalid broadcast timing.");
  const { replay, digest } = replayCompletedPractice(input);
  let state = createBattle(replay.battleId, ...replay.teams);
  const rounds = replay.commands.map(([left, right], index) => {
    const before = scoreboard(state);
    const resolution = resolveBattleRound(state, left, right);
    if (!resolution.accepted) throw new Error(resolution.reason);
    state = resolution.state;
    const start = index * roundTicks;
    return {
      round: index + 1, start, guard: start + guardTick, impact: start + impactTick,
      end: start + roundTicks, event: resolution.event, before, after: scoreboard(state),
    };
  });
  return { digest, winner: state.winner, rounds };
}

export type BroadcastRound = ReturnType<typeof buildBattleBroadcast>["rounds"][number];

/** The impact tick belongs to the new state. Seeking backwards is stateless. */
export function broadcastScoreAt(round: BroadcastRound, tick: number) {
  return tick < round.impact ? round.before : round.after;
}
