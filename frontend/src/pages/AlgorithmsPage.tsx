import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../utils/api";
import { useSEO } from "../hooks/useSEO";
import { getAlgorithmsMetadata } from "../utils/seo";
import type { AlgorithmCategory, AlgorithmSummary } from "../types";

const toneClass = (tone: string | null) => {
  if (tone === "good") return "text-[var(--diff-easy-text)]";
  if (tone === "bad") return "text-[var(--diff-hard-text)]";
  return "text-[var(--diff-medium-text)]";
};

export default function AlgorithmsPage() {
  useSEO(getAlgorithmsMetadata());

  const [categories, setCategories] = useState<AlgorithmCategory[]>([]);
  const [entries, setEntries] = useState<AlgorithmSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      api.get<AlgorithmCategory[]>("/algorithms/categories"),
      api.get<AlgorithmSummary[]>("/algorithms/"),
    ])
      .then(([fetchedCategories, fetchedEntries]) => {
        setCategories(fetchedCategories);
        setEntries(fetchedEntries);
      })
      .catch(() => setError("Could not load the algorithm library."))
      .finally(() => setLoading(false));
  }, []);

  const grouped = useMemo(() => {
    const map = new Map<string, AlgorithmSummary[]>();
    entries.forEach((entry) => {
      const list = map.get(entry.categorySlug) ?? [];
      list.push(entry);
      map.set(entry.categorySlug, list);
    });
    return map;
  }, [entries]);

  return (
    <div className="mx-auto max-w-6xl px-6 py-10">
      <div className="mb-10 max-w-3xl">
        <p className="text-[12px] font-bold uppercase tracking-[0.09em] text-[var(--accent-text)]">
          Reference library
        </p>
        <h1 className="mt-2 font-display text-4xl font-semibold text-[var(--text-primary)]">
          Algorithms &amp; Data Structures
        </h1>
        <p className="mt-3 text-[15px] text-[var(--text-secondary)]">
          Definitions, worked diagrams, Python implementations and complexity tables for the sorting
          algorithms and data structures that come up in interviews.
        </p>
      </div>

      {loading && (
        <div className="rounded-2xl border border-[var(--border-default)] bg-[var(--bg-surface)] p-8 text-[var(--text-muted)]">
          Loading the library…
        </div>
      )}

      {error && !loading && (
        <div className="rounded-2xl border border-[var(--border-default)] bg-[var(--bg-surface)] p-8 text-[var(--diff-hard-text)]">
          {error}
        </div>
      )}

      {!loading && !error &&
        categories.map((category) => {
          const items = grouped.get(category.slug) ?? [];
          if (items.length === 0) return null;
          return (
            <section key={category.slug} className="mb-12">
              <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
                <h2 className="font-display text-2xl font-semibold text-[var(--text-primary)]">
                  {category.title}
                </h2>
                <span className="text-[12.5px] text-[var(--text-faint)]">
                  {items.length} {items.length === 1 ? "entry" : "entries"}
                </span>
              </div>
              {category.description && (
                <p className="mb-5 max-w-3xl text-[13.5px] text-[var(--text-muted)]">{category.description}</p>
              )}
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {items.map((entry) => (
                  <Link
                    key={entry.slug}
                    to={`/algorithms/${entry.slug}`}
                    className="group flex h-full flex-col rounded-2xl border border-[var(--border-default)] bg-[var(--bg-surface)] p-5 shadow-sm transition hover:border-[var(--accent-text)] hover:shadow-md"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <h3 className="font-display text-[17px] font-semibold text-[var(--text-primary)] group-hover:text-[var(--accent-text)]">
                        {entry.name}
                      </h3>
                      <span className="text-[var(--text-faint)] transition group-hover:translate-x-0.5 group-hover:text-[var(--accent-text)]">
                        →
                      </span>
                    </div>
                    <p className="mt-2 flex-1 text-[13px] leading-relaxed text-[var(--text-secondary)]">
                      {entry.tagline}
                    </p>
                    <div className="mt-4 flex flex-wrap gap-1.5">
                      {entry.complexities.slice(0, 3).map((item) => (
                        <span
                          key={`${entry.slug}-${item.label}`}
                          className="rounded-full border border-[var(--border-default)] bg-[var(--bg-raised)] px-2 py-0.5 font-mono text-[11px]"
                        >
                          <span className="text-[var(--text-faint)]">{item.label} </span>
                          <span className={toneClass(item.tone)}>{item.value}</span>
                        </span>
                      ))}
                    </div>
                  </Link>
                ))}
              </div>
            </section>
          );
        })}
    </div>
  );
}
