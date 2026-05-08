import { useState, useRef, useEffect } from 'react';

const STAT_DISPLAY = [
  { key: 'wins', label: 'Wins', suffix: '' },
  { key: 'losses', label: 'Losses', suffix: '' },
  { key: 'win_pct', label: 'Win %', suffix: '', format: v => (v * 100).toFixed(1) + '%' },
  { key: 'off_rtg', label: 'Off. Efficiency', suffix: '', format: v => v?.toFixed(1) },
  { key: 'def_rtg', label: 'Def. Efficiency', suffix: '', format: v => v?.toFixed(1) },
  { key: 'net_rtg', label: 'Net Rating', suffix: '', format: v => (v > 0 ? '+' : '') + v?.toFixed(1) },
  { key: 'pace', label: 'Tempo', suffix: '', format: v => v?.toFixed(1) },
  { key: 'sos', label: 'SOS', suffix: '', format: v => (v > 0 ? '+' : '') + v?.toFixed(2) },
  { key: 'pts_per_game', label: 'PPG', suffix: '', format: v => v?.toFixed(1) },
  { key: 'opp_pts_per_game', label: 'Opp PPG', suffix: '', format: v => v?.toFixed(1) },
];

/**
 * Team selection panel with searchable dropdown and stat card.
 * teams is an array of {name, seed, region} objects.
 */
export default function TeamSelector({ label, teams, selectedTeam, stats, onSelect, color }) {
  const [query, setQuery] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const [highlightIdx, setHighlightIdx] = useState(0);
  const dropdownRef = useRef(null);
  const inputRef = useRef(null);

  const filtered = query
    ? teams.filter(t => t.name.toLowerCase().includes(query.toLowerCase()))
    : teams;

  useEffect(() => {
    setHighlightIdx(0);
  }, [query]);

  useEffect(() => {
    function handleClickOutside(e) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setIsOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  function handleSelect(teamName) {
    onSelect(teamName);
    setQuery('');
    setIsOpen(false);
    inputRef.current?.blur();
  }

  function handleKeyDown(e) {
    if (!isOpen) return;
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setHighlightIdx(i => Math.min(i + 1, filtered.length - 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setHighlightIdx(i => Math.max(i - 1, 0));
    } else if (e.key === 'Enter' && filtered[highlightIdx]) {
      handleSelect(filtered[highlightIdx].name);
    } else if (e.key === 'Escape') {
      setIsOpen(false);
    }
  }

  // Find the selected team's tournament info
  const selectedInfo = teams.find(t => t.name === selectedTeam);

  const borderColor = color === 'orange' ? 'border-orange-500/50' : 'border-blue-500/50';
  const labelColor = color === 'orange' ? 'text-orange-400' : 'text-blue-400';

  return (
    <div className="team-panel" ref={dropdownRef}>
      <h3 className={`text-sm font-semibold uppercase tracking-wider mb-3 ${labelColor}`}>
        {label}
      </h3>

      {/* Searchable dropdown */}
      <div className="relative mb-4">
        <input
          ref={inputRef}
          type="text"
          className="search-input"
          placeholder="Search for a team..."
          value={isOpen ? query : (selectedTeam || '')}
          onChange={e => { setQuery(e.target.value); setIsOpen(true); }}
          onFocus={() => { setIsOpen(true); setQuery(''); }}
          onKeyDown={handleKeyDown}
        />
        {isOpen && filtered.length > 0 && (
          <div className="absolute z-50 w-full mt-1 bg-dark border border-white/20 rounded-xl
                          max-h-60 overflow-y-auto shadow-xl">
            {filtered.map((team, i) => (
              <div
                key={team.name}
                className={`dropdown-item flex justify-between items-center ${i === highlightIdx ? 'active' : ''}`}
                onMouseEnter={() => setHighlightIdx(i)}
                onClick={() => handleSelect(team.name)}
              >
                <span>{team.name}</span>
                <span className="text-xs text-gray-500">
                  #{team.seed} {team.region}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Stat card */}
      {stats && selectedTeam && (
        <div className={`stat-card border ${borderColor} fade-in-up`}>
          <h4 className="font-bold text-lg mb-1">{stats.school || selectedTeam}</h4>
          <div className="flex items-center gap-2 mb-3">
            {selectedInfo?.region && (
              <span className="text-gray-400 text-xs">{selectedInfo.region} Region</span>
            )}
            {selectedInfo?.seed && (
              <span className="inline-block bg-primary/20 text-primary text-xs font-bold px-2 py-0.5 rounded-full">
                #{selectedInfo.seed} Seed
              </span>
            )}
          </div>
          <div className="grid grid-cols-2 gap-2 text-sm">
            {STAT_DISPLAY.map(({ key, label: statLabel, format }) => {
              const val = stats[key];
              if (val == null) return null;
              const display = format ? format(val) : val;
              return (
                <div key={key} className="flex justify-between">
                  <span className="text-gray-400">{statLabel}</span>
                  <span className="font-mono font-semibold">{display}</span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {!selectedTeam && (
        <div className="stat-card border border-dashed border-white/10 flex items-center justify-center h-48">
          <p className="text-gray-500 text-sm">Select a team to see stats</p>
        </div>
      )}
    </div>
  );
}
