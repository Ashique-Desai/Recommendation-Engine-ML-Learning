export function GenreChips({ genres, selected, onToggle }: {
  genres: string[];
  selected: string[];
  onToggle: (genre: string) => void;
}) {
  return (
    <div className="chips" role="group" aria-label="Filter by genre">
      {genres.map((g) => (
        <button key={g} className={`chip${selected.includes(g) ? " chip-on" : ""}`} aria-pressed={selected.includes(g)} onClick={() => onToggle(g)}>
          {g}
        </button>
      ))}
    </div>
  );
}
