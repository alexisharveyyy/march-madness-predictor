import UpsetAlert from './UpsetAlert';

/**
 * Displays the prediction result with probability bar and key advantages.
 */
export default function PredictionResult({ result }) {
  if (!result) return null;

  const {
    team_a,
    team_b,
    team_a_win_prob,
    team_b_win_prob,
    predicted_winner,
    key_advantages,
    is_upset,
  } = result;

  const pctA = (team_a_win_prob * 100).toFixed(1);
  const pctB = (team_b_win_prob * 100).toFixed(1);
  const advA = key_advantages?.[team_a] || [];
  const advB = key_advantages?.[team_b] || [];

  return (
    <div className="fade-in-up mt-8">
      {/* Upset alert */}
      {is_upset && <UpsetAlert winner={predicted_winner} />}

      {/* Winner announcement */}
      <div className="text-center mb-6">
        <p className="text-gray-400 text-sm uppercase tracking-wider mb-1">Predicted Winner</p>
        <h2 className="text-4xl font-black text-white">
          {predicted_winner}
        </h2>
      </div>

      {/* Probability bar */}
      <div className="mb-6">
        <div className="flex justify-between items-end mb-2">
          <div className="text-left">
            <p className="text-sm text-gray-400">{team_a}</p>
            <p className="text-2xl font-bold text-orange-400">{pctA}%</p>
          </div>
          <div className="text-right">
            <p className="text-sm text-gray-400">{team_b}</p>
            <p className="text-2xl font-bold text-blue-400">{pctB}%</p>
          </div>
        </div>
        <div className="prob-bar bg-dark border border-white/10">
          <div
            className="h-full bg-gradient-to-r from-orange-500 to-orange-400 transition-all duration-1000 ease-out"
            style={{ width: `${pctA}%` }}
          />
          <div
            className="h-full bg-gradient-to-r from-blue-400 to-blue-500 transition-all duration-1000 ease-out"
            style={{ width: `${pctB}%` }}
          />
        </div>
      </div>

      {/* Key advantages */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="stat-card">
          <h4 className="font-semibold text-orange-400 mb-3 text-sm uppercase tracking-wider">
            {team_a} Advantages
          </h4>
          {advA.length > 0 ? (
            <ul className="space-y-2">
              {advA.map((adv, i) => (
                <li key={i} className="flex items-start gap-2 text-sm">
                  <span className="text-green-400 mt-0.5">&#9650;</span>
                  <span>{adv}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-gray-500 text-sm">No significant advantages</p>
          )}
        </div>
        <div className="stat-card">
          <h4 className="font-semibold text-blue-400 mb-3 text-sm uppercase tracking-wider">
            {team_b} Advantages
          </h4>
          {advB.length > 0 ? (
            <ul className="space-y-2">
              {advB.map((adv, i) => (
                <li key={i} className="flex items-start gap-2 text-sm">
                  <span className="text-green-400 mt-0.5">&#9650;</span>
                  <span>{adv}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-gray-500 text-sm">No significant advantages</p>
          )}
        </div>
      </div>
    </div>
  );
}
