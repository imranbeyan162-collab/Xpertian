// web/components/record.tsx
import type { PersonRecord, TopicRecord, Versus } from "../lib/api";
import { describeOpponents, ordinal } from "../lib/format";
import { TOP_LEVEL } from "../lib/points";
import { SCORE_NUMBER } from "../lib/styles";

// "You 3, Sara 5", from the matches for points you both played
function VersusRow({ versus, name }: { versus: Versus; name: string }) {
  const ties = versus.matches - versus.won - versus.lost;
  return (
    <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 rounded-xl bg-mist px-4 py-3.5">
      <p className="text-sm text-graphite">
        You and <bdi>{name}</bdi>, {versus.matches} {versus.matches === 1 ? "match" : "matches"}
        {ties > 0 && `, ${ties} ${ties === 1 ? "tie" : "ties"}`}
      </p>
      <p className="text-base font-semibold tabular-nums text-ink">
        You {versus.won}, <bdi>{name}</bdi> {versus.lost}
      </p>
    </div>
  );
}

// One topic: points, level, opponents beaten and the latest places
function TopicRow({ topic }: { topic: TopicRecord }) {
  return (
    <li className="border-b border-rule py-5 last:border-b-0">
      <div className="flex items-end justify-between gap-4">
        <div className="min-w-0">
          <h3 className="text-[15px] font-semibold text-ink">{topic.name}</h3>
          <p className="mt-0.5 text-sm text-graphite">
            Level {topic.level} of {TOP_LEVEL}
            {topic.met > 0 && `, ${describeOpponents(topic.beaten, topic.met)}`}
          </p>
        </div>
        <p className={`${SCORE_NUMBER} text-4xl leading-none text-ink`}>
          {topic.points.toLocaleString("en")}
          <span className="sr-only"> points</span>
        </p>
      </div>
      {topic.latest.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-1.5 text-sm">
          <span className="mr-1.5 text-graphite">{topic.latest.length === 1 ? "Last match" : `Last ${topic.latest.length}`}</span>
          <ol aria-label="Latest places, newest first" className="flex flex-wrap gap-1.5">
            {topic.latest.map((finish, index) => (
              <li
                key={index}
                title={`${ordinal(finish.place)} of ${finish.players}`}
                className={`rounded-lg px-2.5 py-1 font-medium tabular-nums ${
                  finish.place === 1 ? "bg-medal text-on-medal" : "bg-mist text-ink"
                }`}
              >
                {ordinal(finish.place)}
                <span className="sr-only"> of {finish.players}</span>
              </li>
            ))}
          </ol>
        </div>
      )}
    </li>
  );
}

// How well someone plays: you against them, then every topic they play for points
export function RecordSection({ record, name, self }: { record: PersonRecord | null; name: string; self: boolean }) {
  if (record === null) {
    return <p className="mt-10 text-[15px] text-graphite">Couldn&apos;t load the matches. Refresh the page.</p>;
  }
  return (
    <section aria-labelledby="record-title" className="mt-6 sm:mt-8">
      {record.versus && record.versus.matches > 0 && <VersusRow versus={record.versus} name={name} />}
      <h2 id="record-title" className="mt-6 border-b border-rule pb-3 sm:mt-8 sm:pb-4 text-lg font-semibold text-ink">
        Points
      </h2>
      {record.topics.length > 0 ? (
        <ul>
          {record.topics.map((topic) => (
            <TopicRow key={topic.key} topic={topic} />
          ))}
        </ul>
      ) : (
        <p className="mt-4 text-[15px] text-graphite">
          {self ? "You haven't played for points yet." : "Hasn't played for points yet."}
        </p>
      )}
    </section>
  );
}
