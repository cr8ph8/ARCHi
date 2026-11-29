import { expect, it } from "vitest";
import { buildBattleBroadcast, broadcastScoreAt } from "./battle-broadcast";
import { createBattle, createBattleCommand, choosePracticeCommand, resolveBattleRound } from "./battle-engine";
import type { BattleTeamSetup } from "./battle-engine";

const timing = { roundTicks: 168, guardTick: 39, impactTick: 87 };
function fixture() {
  const teams: [BattleTeamSetup, BattleTeamSetup] = [
    { id: "one", label: "Coast", bondRole: "guardian", roster: [{ id: "seal", name: "Seal", role: "guardian" }] },
    { id: "two", label: "Sky", bondRole: "muse", roster: [{ id: "bird", name: "Bird", role: "muse" }] },
  ];
  const battleId = "9ea10000-0019-4118-a01a-000000000009";
  let state = createBattle(battleId, ...teams);
  while (state.status === "active") {
    const action = [1, 4, 6].includes(state.round) ? "signature" : "pulse";
    const result = resolveBattleRound(state, createBattleCommand(state, "one", action), choosePracticeCommand(state, "two"));
    if (!result.accepted) throw Error(result.reason);
    state = result.state;
  }
  return { rulesVersion: 1, battleId, teams, commands: state.history.map(e => e.commands) };
}

it("holds both scores through windup then resolves simultaneous damage and self-cost", () => {
  const broadcast = buildBattleBroadcast(fixture(), timing);
  const first = broadcast.rounds[0];
  expect(broadcastScoreAt(first, first.impact - 1).map(s => s.cards[0].integrity)).toEqual([36, 36]);
  expect(broadcastScoreAt(first, first.impact).map(s => s.cards[0].integrity)).toEqual([32, 29]);
  expect(first.event.outcomes[0].damageAbsorbed).toBe(7);
  expect(broadcastScoreAt(first, first.guard)).toEqual(first.before);
  expect(broadcast.rounds.at(-1)?.after.map(s => s.cards[0].integrity)).toEqual([3, 0]);
  expect(broadcast.winner).toBe("one");
});

it("preserves the replay identity when pacing changes and rejects stale commands", () => {
  const replay = fixture();
  expect(buildBattleBroadcast(replay, timing).digest).toBe(buildBattleBroadcast(replay, { ...timing, roundTicks: 220 }).digest);
  expect(() => buildBattleBroadcast(replay, { ...timing, impactTick: timing.guardTick })).toThrow();
  const altered = structuredClone(replay);
  Object.assign(altered.commands[1][1], { baseRevision: "stale" });
  expect(() => buildBattleBroadcast(altered, timing)).toThrow();
});
