// web/lib/points.ts
// How a challenge turns places into points. The server uses the same rule.

// A challenge has 2 to 10 players
export const MIN_PLAYERS = 2;
export const MAX_PLAYERS = 10;

// Points for each place, from first to last.
// First place wins 5 points for every player (10 against one person, 50 against nine),
// and each place below it wins 10 fewer. The bottom half loses the same amounts in reverse,
// and when the number of players is odd, the place in the middle gets 0.
//   2 players: +10 -10
//   5 players: +25 +15 0 -15 -25
//  10 players: +50 +40 +30 +20 +10 -10 -20 -30 -40 -50
export function pointsByPlace(players: number): number[] {
  const count = Math.max(MIN_PLAYERS, Math.min(MAX_PLAYERS, Math.floor(players)));
  const winners = Math.floor(count / 2);
  const top = 5 * count;
  const points: number[] = [];
  for (let place = 1; place <= count; place += 1) {
    const fromBottom = count + 1 - place;
    if (place <= winners) {
      points.push(top - 10 * (place - 1));
    } else if (fromBottom <= winners) {
      points.push(-(top - 10 * (fromBottom - 1)));
    } else {
      points.push(0);
    }
  }
  return points;
}

// The most one challenge can give or take
export const MAX_POINTS = 5 * MAX_PLAYERS;

// +25, 0 and −15 (with a real minus sign, which lines up better with the plus)
export function formatPoints(points: number): string {
  if (points > 0) return `+${points}`;
  if (points < 0) return `−${Math.abs(points)}`;
  return "0";
}
