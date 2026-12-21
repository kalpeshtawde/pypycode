import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../utils/api";
import { useSEO } from "../hooks/useSEO";
import { getSystemDesignMetadata } from "../utils/seo";
import type { SystemDesignCategory, SystemDesignSummary } from "../types";

export default function SystemDesignPage() {
  useSEO(getSystemDesignMetadata());

  const [categories, setCategories] = useState<SystemDesignCategory[]>([]);
  const [components, setComponents] = useState<SystemDesignSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      api.get<SystemDesignCategory[]>("/system-design/categories"),
      api.get<SystemDesignSummary[]>("/system-design/"),
    ])
      .then(([fetchedCategories, fetchedComponents]) => {
        setCategories(fetchedCategories);
        setComponents(fetchedComponents);
      })
      .catch(() => setError("Could not load the system design library."))
      .finally(() => setLoading(false));
  }, []);

  const grouped = useMemo(() => {
    const map = new Map<string, SystemDesignSummary[]>();
    components.forEach((component) => {
      const list = map.get(component.categorySlug) ?? [];
      list.push(component);
      map.set(component.categorySlug, list);
    });
    return map;
  }, [components]);

  return (
    <div className="mx-auto max-w-6xl px-6 py-10">
      <div className="mb-10 max-w-3xl">
        <p className="text-[12px] font-bold uppercase tracking-[0.09em] text-[var(--accent-text)]">
          Reference library
        </p>
        <h1 className="mt-2 font-display text-4xl font-semibold text-[var(--text-primary)]">
          System Design
        </h1>
        <p className="mt-3 text-[15px] text-[var(--text-secondary)]">
          The components large systems are built from — what each one does, how it fails, the trade-offs
          it forces, and the diagrams worth drawing on a whiteboard.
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
                  {items.length} {items.length === 1 ? "component" : "components"}
                </span>
              </div>
              {category.description && (
                <p className="mb-5 max-w-3xl text-[13.5px] text-[var(--text-muted)]">{category.description}</p>
              )}
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {items.map((component) => (
                  <Link
                    key={component.slug}
                    to={`/system-design/${component.slug}`}
                    className="group flex h-full flex-col rounded-2xl border border-[var(--border-default)] bg-[var(--bg-surface)] p-5 shadow-sm transition hover:border-[var(--accent-text)] hover:shadow-md"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <h3 className="font-display text-[17px] font-semibold text-[var(--text-primary)] group-hover:text-[var(--accent-text)]">
                        {component.name}
                      </h3>
                      <span className="text-[var(--text-faint)] transition group-hover:translate-x-0.5 group-hover:text-[var(--accent-text)]">
                        →
                      </span>
                    </div>
                    <p className="mt-2 flex-1 text-[13px] leading-relaxed text-[var(--text-secondary)]">
                      {component.tagline}
                    </p>
                    <div className="mt-4 flex flex-wrap gap-1.5">
                      {component.attributes.slice(0, 2).map((attribute) => (
                        <span
                          key={`${component.slug}-${attribute.label}`}
                          className="rounded-full border border-[var(--border-default)] bg-[var(--bg-raised)] px-2 py-0.5 font-mono text-[11px] text-[var(--text-muted)]"
                        >
                          {attribute.value}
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
