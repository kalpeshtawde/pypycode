import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../utils/api";
import { useAuthStore } from "../hooks/useAuth";

interface CollectionProblem {
  id: string;
  slug: string;
  title: string;
  difficulty: string;
  tags: string[];
  latestSubmission: { id: string; status: string; createdAt: string } | null;
}

const difficultyClass = (difficulty: string) => {
  if (difficulty === "easy") return "text-[var(--diff-easy-text)]";
  if (difficulty === "hard") return "text-[var(--diff-hard-text)]";
  return "text-[var(--diff-medium-text)]";
};

const statusLabel = (status: string) => {
  if (status === "accepted") return "solved";
  if (status === "wrong_answer") return "wrong answer";
  if (status === "time_limit") return "time limit";
  if (status === "runtime_error") return "runtime error";
  return status;
};

export default function CollectionDetailPage() {
  const { tag } = useParams<{ tag: string }>();
  const { token } = useAuthStore();
  const [problems, setProblems] = useState<CollectionProblem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }
    setLoading(true);
    api
      .get<{ tag: string; problems: CollectionProblem[] }>(`/collections/${encodeURIComponent(tag ?? "")}`, token)
      .then((data) => setProblems(data.problems))
      .catch(() => setError("Could not load this collection."))
      .finally(() => setLoading(false));
  }, [tag, token]);

  if (!token) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-16 text-center">
        <p className="text-[var(--text-secondary)]">Sign in to see your collection.</p>
        <Link to="/auth?redirect=%2Fcollections" className="mt-4 inline-block text-[var(--accent-text)]">
          Sign in →
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-6 py-10">
      <nav className="flex items-center gap-2 text-[13px] text-[var(--text-muted)]">
        <Link to="/collections" className="hover:text-[var(--accent-text)]">Collections</Link>
        <span className="text-[var(--text-faint)]">/</span>
        <span className="text-[var(--text-secondary)]">{tag}</span>
      </nav>

      <header className="mt-4 mb-8">
        <h1 className="font-display text-4xl font-semibold text-[var(--text-primary)]">{tag}</h1>
        <p className="mt-2 text-[14px] text-[var(--text-muted)]">
          {problems.length} {problems.length === 1 ? "problem" : "problems"} tagged by you.
        </p>
      </header>

      {loading && <p className="text-[var(--text-muted)]">Loading…</p>}
      {error && <p className="text-[var(--diff-hard-text)]">{error}</p>}

      {!loading && !error && problems.length === 0 && (
        <div className="rounded-2xl border border-[var(--border-default)] bg-[var(--bg-surface)] p-8 text-[var(--text-secondary)]">
          Nothing tagged <strong>{tag}</strong> yet.
        </div>
      )}

      <div className="space-y-3">
        {problems.map((problem) => (
          <div
            key={problem.slug}
            className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[var(--border-default)] bg-[var(--bg-surface)] p-4 shadow-sm"
          >
            <div className="min-w-0">
              <Link
                to={`/problems/${problem.slug}`}
                className="font-display text-[16px] font-semibold text-[var(--text-primary)] hover:text-[var(--accent-text)]"
              >
                {problem.title}
              </Link>
              <div className="mt-1 flex flex-wrap items-center gap-3 text-[12px]">
                <span className={`font-semibold ${difficultyClass(problem.difficulty)}`}>
                  {problem.difficulty}
                </span>
                {problem.latestSubmission ? (
                  <span className="text-[var(--text-muted)]">
                    Last submission: {statusLabel(problem.latestSubmission.status)}
                  </span>
                ) : (
                  <span className="text-[var(--text-faint)]">Not attempted</span>
                )}
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {problem.latestSubmission && (
                <Link
                  to={`/problems/${problem.slug}?loadSolution=1`}
                  className="rounded-lg border border-[var(--border-default)] px-3 py-1.5 text-[12.5px] text-[var(--text-secondary)] transition hover:border-[var(--accent-text)] hover:text-[var(--accent-text)]"
                >
                  Load my solution
                </Link>
              )}
              <Link
                to={`/playground/${problem.slug}`}
                className="rounded-lg border border-violet-300 px-3 py-1.5 text-[12.5px] text-violet-700 transition hover:bg-violet-50 dark:border-violet-500/40 dark:text-violet-300 dark:hover:bg-violet-500/10"
              >
                Practice
              </Link>
              <Link
                to={`/problems/${problem.slug}`}
                className="rounded-lg bg-emerald-600 px-3 py-1.5 text-[12.5px] font-semibold text-white transition hover:bg-emerald-700"
              >
                Solve
              </Link>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
