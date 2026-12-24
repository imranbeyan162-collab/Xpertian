// web/lib/format.ts
// Small helpers that turn numbers into friendly words.

// 300 -> "5 min", 45 -> "45 sec"
export function formatTimer(seconds: number): string {
  if (seconds < 60) {
    return `${seconds} sec`;
  }
  return `${Math.round(seconds / 60)} min`;
}

// 300 -> "5 minutes", 60 -> "1 minute", 45 -> "45 seconds", 90 -> "1 min 30 sec"
export function formatDuration(seconds: number): string {
  if (seconds < 60) {
    return `${seconds} seconds`;
  }
  const minutes = Math.floor(seconds / 60);
  const rest = seconds % 60;
  if (rest > 0) {
    return `${minutes} min ${rest} sec`;
  }
  return `${minutes} ${minutes === 1 ? "minute" : "minutes"}`;
}

// 65 -> "1:05"
export function formatClock(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${minutes}:${String(seconds).padStart(2, "0")}`;
}

// 1 -> "1 question", 10 -> "10 questions"
export function countQuestions(count: number): string {
  return `${count} ${count === 1 ? "question" : "questions"}`;
}

// "10 questions, about 30 seconds each"
export function describeChallenge(questionCount: number, secondsEach: number): string {
  return `${countQuestions(questionCount)}, about ${formatDuration(secondsEach)} each`;
}

// The time each question gets on average, in steps of five seconds
export function secondsEach(seconds: number, questionCount: number): number {
  return Math.round(seconds / Math.max(1, questionCount) / 5) * 5;
}

// "beat 41 of 60 opponents". Someone who hasn't beaten anyone yet "played 3 opponents":
// everyone can see this, and nobody should be ashamed of starting.
export function describeOpponents(beaten: number, met: number): string {
  const opponents = `${met.toLocaleString("en")} ${met === 1 ? "opponent" : "opponents"}`;
  return beaten > 0 ? `beat ${beaten.toLocaleString("en")} of ${opponents}` : `played ${opponents}`;
}

// 1 -> "1st", 2 -> "2nd", 11 -> "11th", 23 -> "23rd"
export function ordinal(place: number): string {
  const lastTwo = place % 100;
  if (lastTwo >= 11 && lastTwo <= 13) {
    return `${place}th`;
  }
  const endings: Record<number, string> = { 1: "st", 2: "nd", 3: "rd" };
  return `${place}${endings[place % 10] ?? "th"}`;
}

// "Good morning", "Good afternoon" or "Good evening", from this device's clock
export function greeting(hour: number): string {
  if (hour >= 5 && hour < 12) return "Good morning";
  if (hour >= 12 && hour < 17) return "Good afternoon";
  return "Good evening";
}

// "Maya Chen" -> "Maya". Falls back to the username when there's no name.
export function firstName(displayName: string, username: string): string {
  return displayName.trim().split(/\s+/)[0] || username;
}

// The name to show for a person: their real name if they gave one, otherwise the username
export function nameOf(person: { display_name: string; username: string }): string {
  return person.display_name || person.username;
}
