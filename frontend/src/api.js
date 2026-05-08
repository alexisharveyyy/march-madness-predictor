/**
 * API client for the March Madness prediction backend.
 */

const API_BASE = '/api';

/**
 * Fetch the list of all team names.
 * @returns {Promise<string[]>} Sorted array of team names.
 */
/**
 * Fetch the list of tournament teams with seed and region info.
 * @returns {Promise<Array<{name: string, seed: number, region: string}>>}
 */
export async function fetchTeams() {
  const res = await fetch(`${API_BASE}/teams`);
  if (!res.ok) throw new Error('Failed to fetch teams');
  const data = await res.json();
  return data.teams;
}

/**
 * Fetch the full stat profile for a team.
 * @param {string} teamName - The team name.
 * @returns {Promise<Object>} Team stats object.
 */
export async function fetchTeamStats(teamName) {
  const res = await fetch(`${API_BASE}/team/${encodeURIComponent(teamName)}`);
  if (!res.ok) throw new Error(`Failed to fetch stats for ${teamName}`);
  return res.json();
}

/**
 * Predict the outcome of a head-to-head matchup.
 * @param {string} teamA - Team A name.
 * @param {string} teamB - Team B name.
 * @returns {Promise<Object>} Prediction result with probabilities and advantages.
 */
export async function predictMatchup(teamA, teamB) {
  const res = await fetch(`${API_BASE}/predict`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ team_a: teamA, team_b: teamB }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || 'Prediction failed');
  }
  return res.json();
}
