import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../utils/api";
import { useAuthStore } from "../hooks/useAuth";

interface CollectionTag {
  tag: string;
  count: number;
}

export default function CollectionsPage() {
  const { token } = useAuthStore();
  const navigate = useNavigate();
  const [tags, setTags] = useState<CollectionTag[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .get<CollectionTag[]>("/collections/", token)
      .then(setTags)
      .catch(() => setError("Could not load your collections."))
      .finally(() => setLoading(false));
  }, [token]);

  if (!token) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-16 text-center">
        <h1 className="font-display text-3xl font-semibold text-[var(--text-primary)]">Collections</h1>
        <p className="mt-3 text-[var(--text-secondary)]">
          Sign in to tag problems and build your own collections.
        </p>
        <button
          onClick={() => navigate("/auth?redirect=%2Fcollections")}
          className="mt-6 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
        >
          Sign in
        </button>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-6 py-10">
      <div className="mb-8 max-w-2xl">
        <p className="text-[12px] font-bold uppercase tracking-[0.09em] text-[var(--accent-text)]">
          My collections
        </p>
        <h1 className="mt-2 font-display text-4xl font-semibold text-[var(--text-primary)]">Collections</h1>
        <p className="mt-3 text-[15px] text-[var(--text-secondary)]">
          Private tags you put on problems — like <code className="rounded bg-[var(--bg-raised)] px-1.5 py-0.5 font-mono text-[12.5px]">interview-prep</code>.
          Add them from any problem page, then come back here to work through them.
        </p>
      </div>

      {loading && <p className="text-[var(--text-muted)]">Loading…</p>}
      {error && <p className="text-[var(--diff-hard-text)]">{error}</p>}

      {!loading && !error && tags.length === 0 && (
        <div className="rounded-2xl border border-[var(--border-default)] bg-[var(--bg-surface)] p-8">
          <p className="text-[var(--text-secondary)]">
            No tags yet. Open any problem and add one in the <strong>My tags</strong> row.
          </p>
          <Link to="/problems" className="mt-3 inline-block text-[var(--accent-text)]">
            Browse problems →
          </Link>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        {tags.map((collection) => (
          <Link
            key={collection.tag}
            to={`/collections/${encodeURIComponent(collection.tag)}`}
            className="group flex items-center justify-between rounded-2xl border border-[var(--border-default)] bg-[var(--bg-surface)] p-5 shadow-sm transition hover:border-[var(--accent-text)] hover:shadow-md"
          >
            <div>
              <h2 className="font-display text-[17px] font-semibold text-[var(--text-primary)] group-hover:text-[var(--accent-text)]">
                {collection.tag}
              </h2>
              <p className="mt-1 text-[13px] text-[var(--text-muted)]">
                {collection.count} {collection.count === 1 ? "problem" : "problems"}
              </p>
            </div>
            <span className="text-[var(--text-faint)] transition group-hover:translate-x-0.5 group-hover:text-[var(--accent-text)]">
              →
            </span>
          </Link>
        ))}
      </div>
    </div>
  );
}
