import { useState, useEffect } from 'react';
import TeamSelector from './components/TeamSelector';
import PredictionResult from './components/PredictionResult';
import QuickPicks from './components/QuickPicks';
import { fetchTeams, fetchTeamStats, predictMatchup } from './api';

export default function App() {
  const [teams, setTeams] = useState([]);
  const [teamA, setTeamA] = useState(null);
  const [teamB, setTeamB] = useState(null);
  const [statsA, setStatsA] = useState(null);
  const [statsB, setStatsB] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [teamsLoading, setTeamsLoading] = useState(true);

  // Load team list on mount
  useEffect(() => {
    fetchTeams()
      .then(setTeams)
      .catch(e => setError('Failed to load teams. Is the API server running?'))
      .finally(() => setTeamsLoading(false));
  }, []);

  // Load stats when team A changes
  useEffect(() => {
    if (!teamA) { setStatsA(null); return; }
    fetchTeamStats(teamA)
      .then(setStatsA)
      .catch(() => setStatsA(null));
  }, [teamA]);

  // Load stats when team B changes
  useEffect(() => {
    if (!teamB) { setStatsB(null); return; }
    fetchTeamStats(teamB)
      .then(setStatsB)
      .catch(() => setStatsB(null));
  }, [teamB]);

  async function handlePredict() {
    if (!teamA || !teamB) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await predictMatchup(teamA, teamB);
      setResult(res);
    } catch (e) {
      setError(e.message || 'Prediction failed');
    } finally {
      setLoading(false);
    }
  }

  function handleSwap() {
    setTeamA(teamB);
    setTeamB(teamA);
    setStatsA(statsB);
    setStatsB(statsA);
    setResult(null);
  }

  function handleQuickPick(a, b) {
    setTeamA(a);
    setTeamB(b);
    setResult(null);
  }

  return (
    <div className="min-h-screen bg-darker">
      {/* Header */}
      <header className="border-b border-white/10 bg-dark/50 backdrop-blur-sm sticky top-0 z-40">
        <div className="max-w-6xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-3xl">🏀</span>
            <div>
              <h1 className="text-xl font-black text-white tracking-tight">
                March Madness Predictor
              </h1>
              <p className="text-xs text-gray-500">2025-26 Season &middot; Head-to-Head Matchup Analysis</p>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 py-8">
        {teamsLoading ? (
          <div className="flex justify-center items-center h-64">
            <div className="animate-spin rounded-full h-10 w-10 border-t-2 border-b-2 border-primary" />
          </div>
        ) : (
          <>
            {/* Team selection */}
            <div className="flex flex-col md:flex-row gap-4 items-stretch">
              <TeamSelector
                label="Team A"
                teams={teams}
                selectedTeam={teamA}
                stats={statsA}
                onSelect={setTeamA}
                color="orange"
              />

              {/* Center controls */}
              <div className="flex flex-col items-center justify-center gap-4 py-4 md:py-0">
                <button
                  onClick={handleSwap}
                  className="btn-swap"
                  title="Swap teams"
                  disabled={!teamA && !teamB}
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
                  </svg>
                </button>

                <span className="text-2xl font-black text-gray-600">VS</span>

                <button
                  onClick={handlePredict}
                  disabled={!teamA || !teamB || loading}
                  className="btn-primary disabled:opacity-30 disabled:cursor-not-allowed disabled:transform-none"
                >
                  {loading ? (
                    <span className="flex items-center gap-2">
                      <div className="animate-spin rounded-full h-4 w-4 border-t-2 border-b-2 border-white" />
                      Predicting...
                    </span>
                  ) : (
                    'Predict Matchup'
                  )}
                </button>
              </div>

              <TeamSelector
                label="Team B"
                teams={teams}
                selectedTeam={teamB}
                stats={statsB}
                onSelect={setTeamB}
                color="blue"
              />
            </div>

            {/* Error message */}
            {error && (
              <div className="mt-6 bg-red-500/10 border border-red-500/30 text-red-400 px-4 py-3 rounded-xl text-sm text-center fade-in-up">
                {error}
              </div>
            )}

            {/* Prediction result */}
            <PredictionResult result={result} />

            {/* Quick picks */}
            <QuickPicks teams={teams} onSelect={handleQuickPick} />
          </>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-white/5 mt-16 py-6 text-center text-gray-600 text-xs">
        Built with current 2025-26 season data &middot; No historical tournament data used
      </footer>
    </div>
  );
}
