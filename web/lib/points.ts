// web/lib/points.ts
// How a challenge turns places into points. The server uses the same rule.

import type { TopicPoints } from "./api";

// A challenge has 2 to 10 players
export const MIN_PLAYERS = 2;
export const MAX_PLAYERS = 10;

// What a win and a loss are worth against one other person. It depends on your own points:
// you climb fast at first, and from 2,000 on, what you win comes from the people you beat.
export const BANDS = [
  { from: 0, name: "Under 1,000", win: 100, loss: 0 },
  { from: 1000, name: "1,000 to 1,999", win: 50, loss: 25 },
  { from: 2000, name: "2,000 and up", win: 25, loss: 25 },
];

// Points only count when nobody is further apart than this
export const MAX_APART = 400;

// Every 500 points is a level. From level 10 on, the questions stay at their hardest, but points never stop,
// so people only ever see "Level 4", never "Level 4 of 10".
export const POINTS_PER_LEVEL = 500;
export const TOP_LEVEL = 10;

// What each place is worth to someone with this many points, from first to last.
// In a bigger group the amount is shared out by place: first of ten wins it 5 times, last of ten loses it
// 5 times, and when the number of players is odd, the place in the middle gets 0.
//   2 players under 1,000: +100 0
//   5 players from 2,000 on: +63 +38 0 -38 -63
export function pointsByPlace(players: number, yourPoints: number): number[] {
  const count = Math.max(MIN_PLAYERS, Math.min(MAX_PLAYERS, Math.floor(players)));
  const winners = Math.floor(count / 2);
  const { win, loss } = BANDS.findLast((band) => yourPoints >= band.from) ?? BANDS[0];
  const points: number[] = [];
  for (let place = 1; place <= count; place += 1) {
    const fromBottom = count + 1 - place;
    if (place <= winners) {
      points.push(Math.round((count / 2 - (place - 1)) * win));
    } else if (fromBottom <= winners) {
      // 0 - x instead of -x, so losing nothing is 0 and not -0
      points.push(0 - Math.round((count / 2 - (fromBottom - 1)) * loss));
    } else {
      points.push(0);
    }
  }
  return points;
}

// "400 more points to level 3", or where you'll start in a topic you haven't played yet
export function describeProgress(topic: TopicPoints): string {
  if (topic.start_from) return `You'll start at ${topic.points.toLocaleString("en")}, because of your ${topic.start_from} points`;
  if (topic.level >= TOP_LEVEL) return "The hardest questions, and your points keep counting";
  return `${topic.level * POINTS_PER_LEVEL - topic.points} more points to level ${topic.level + 1}`;
}

// The same in a full sentence, for when you're about to play
export function describeLevel(topic: TopicPoints): string {
  const points = topic.points.toLocaleString("en");
  return topic.start_from
    ? `You'll start ${topic.name} at level ${topic.level} with ${points} points, because of your ${topic.start_from} points.`
    : `You're at level ${topic.level} in ${topic.name}, with ${points} points.`;
}

// Strong players can only win or lose points a few times a day. Playing for fun has no limit.
export function describeLeftToday(left: number): string {
  return left > 0
    ? `You have ${left} ${left === 1 ? "challenge" : "challenges"} for points left today. After that, you can keep playing just for fun.`
    : "You've played all your challenges for points today. You can keep playing just for fun.";
}

// +25, 0 and −15 (with a real minus sign, which lines up better with the plus)
export function formatPoints(points: number): string {
  if (points > 0) return `+${points}`;
  if (points < 0) return `−${Math.abs(points)}`;
  return "0";
}
