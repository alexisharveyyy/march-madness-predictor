const MATCHUPS = [
  ['Duke', 'Connecticut'],
  ['Arizona', 'Purdue'],
  ['Florida', 'Houston'],
  ['Michigan', 'Iowa State'],
  ['Kansas', 'Michigan State'],
  ['Gonzaga', 'Arkansas'],
  ['Alabama', 'Tennessee'],
  ['North Carolina', 'Virginia Commonwealth'],
];

/**
 * Quick pick buttons for popular tournament matchups.
 * teams is an array of {name, seed, region} objects.
 */
export default function QuickPicks({ teams, onSelect }) {
  const teamNames = new Set(teams.map(t => t.name));

  const available = MATCHUPS.filter(
    ([a, b]) => teamNames.has(a) && teamNames.has(b)
  );

  if (available.length === 0) return null;

  return (
    <div className="mt-8">
      <h3 className="text-sm font-semibold uppercase tracking-wider text-gray-400 mb-3 text-center">
        Quick Picks
      </h3>
      <div className="flex flex-wrap justify-center gap-2">
        {available.map(([a, b]) => (
          <button
            key={`${a}-${b}`}
            onClick={() => onSelect(a, b)}
            className="bg-white/5 hover:bg-white/10 border border-white/10 hover:border-primary/50
                       text-xs text-gray-300 hover:text-white px-3 py-1.5 rounded-lg
                       transition-all duration-200"
          >
            {a} vs {b}
          </button>
        ))}
      </div>
    </div>
  );
}
