import type { TasteTwin } from "@/lib/types";

export function TasteTwins({ twins }: { twins: TasteTwin[] }) {
  if (!twins.length) return null;
  const max = Math.max(...twins.map((t) => t.similarity), 1e-9);
  return (
    <aside className="twins">
      <h2>Your taste twins</h2>
      <p className="muted small">
        Anonymous MovieLens raters whose ratings line up most closely with yours. Their opinions shape your picks.
      </p>
      <ol>
        {twins.map((t) => (
          <li key={t.userId} className="twin">
            <div className="twin-head">
              <span className="twin-name">Rater #{t.userId}</span>
              <span className="muted small">{t.numRatings} ratings</span>
            </div>
            <div className="bar" aria-label={`Similarity ${Math.round((t.similarity / max) * 100)}% of your closest twin`}>
              <span style={{ width: `${Math.max(4, (t.similarity / max) * 100)}%` }} />
            </div>
            <p className="small">
              {t.sharedCount} movie{t.sharedCount === 1 ? "" : "s"} in common
              {t.bothLoved.length > 0 && (
                <>
                  {" "}· you both loved <em>{t.bothLoved.map((m) => m.title).join(", ")}</em>
                </>
              )}
            </p>
          </li>
        ))}
      </ol>
    </aside>
  );
}
