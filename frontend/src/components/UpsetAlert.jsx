/**
 * Upset alert badge shown when the lower-seeded team is predicted to win.
 */
export default function UpsetAlert({ winner }) {
  return (
    <div className="flex justify-center mb-4 fade-in-up">
      <div className="bg-accent/20 border border-accent/50 text-accent px-4 py-2 rounded-full
                      text-sm font-bold uppercase tracking-wider pulse-glow">
        Upset Alert &mdash; {winner} predicted to pull the upset!
      </div>
    </div>
  );
}
