import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import { api } from "../utils/api";
import { useSEO } from "../hooks/useSEO";
import { getSystemDesignComponentMetadata } from "../utils/seo";
import type { SystemDesignDetail, SystemDesignSummary } from "../types";
import MermaidDiagram from "../components/MermaidDiagram";

function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <div
      className={`rounded-2xl border border-[var(--border-default)] bg-[var(--bg-surface)] shadow-sm ${className}`}
    >
      {children}
    </div>
  );
}

function Markdown({ text }: { text: string }) {
  return (
    <ReactMarkdown
      components={{
        p: ({ children }) => (
          <p className="mb-3 text-[14.5px] leading-relaxed text-[var(--text-secondary)] last:mb-0">{children}</p>
        ),
        strong: ({ children }) => (
          <strong className="font-semibold text-[var(--text-primary)]">{children}</strong>
        ),
        em: ({ children }) => <em className="italic">{children}</em>,
        code: ({ children }) => (
          <code className="rounded border border-[var(--border-subtle)] bg-[var(--bg-raised)] px-1.5 py-0.5 font-mono text-[12.5px] text-[var(--text-primary)]">
            {children}
          </code>
        ),
        ul: ({ children }) => <ul className="mb-3 list-disc pl-5 text-[var(--text-secondary)]">{children}</ul>,
        li: ({ children }) => <li className="mb-1 text-[14.5px]">{children}</li>,
      }}
    >
      {text}
    </ReactMarkdown>
  );
}

export default function SystemDesignDetailPage() {
  const { slug } = useParams<{ slug: string }>();
  const [entry, setEntry] = useState<SystemDesignDetail | null>(null);
  const [siblings, setSiblings] = useState<SystemDesignSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);

    api
      .get<SystemDesignDetail>(`/system-design/${slug}`)
      .then((data) => {
        if (active) setEntry(data);
      })
      .catch(() => {
        if (!active) return;
        setError("That component does not exist.");
        setEntry(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    api
      .get<SystemDesignSummary[]>("/system-design/")
      .then((items) => {
        if (active) setSiblings(items);
      })
      .catch(() => undefined);

    return () => {
      active = false;
    };
  }, [slug]);

  const metadata = useMemo(
    () =>
      entry
        ? getSystemDesignComponentMetadata({
            name: entry.name,
            slug: entry.slug,
            tagline: entry.tagline,
            categoryTitle: entry.categoryTitle,
          })
        : null,
    [entry],
  );
  useSEO(metadata);

  const related = useMemo(
    () => siblings.filter((item) => entry && item.categorySlug === entry.categorySlug && item.slug !== entry.slug),
    [siblings, entry],
  );

  if (loading) {
    return <div className="mx-auto max-w-6xl px-6 py-10 text-[var(--text-muted)]">Loading…</div>;
  }

  if (error || !entry) {
    return (
      <div className="mx-auto max-w-6xl px-6 py-10">
        <p className="text-[var(--text-secondary)]">{error ?? "Not found."}</p>
        <Link to="/system-design" className="mt-4 inline-block text-[var(--accent-text)]">
          ← Back to the library
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-6 py-8">
      <nav className="flex flex-wrap items-center gap-2 text-[13px] text-[var(--text-muted)]">
        <Link to="/system-design" className="hover:text-[var(--accent-text)]">System Design</Link>
        <span className="text-[var(--text-faint)]">/</span>
        <span>{entry.categoryTitle}</span>
        <span className="text-[var(--text-faint)]">/</span>
        <span className="text-[var(--text-secondary)]">{entry.name}</span>
      </nav>

      <header className="mt-5 mb-8 max-w-3xl">
        <p className="text-[12px] font-bold uppercase tracking-[0.09em] text-[var(--accent-text)]">
          {entry.categoryTitle}
        </p>
        <h1 className="mt-2 font-display text-4xl font-semibold leading-tight text-[var(--text-primary)]">
          {entry.name}
        </h1>
        <p className="mt-3 text-[15.5px] text-[var(--text-secondary)]">{entry.tagline}</p>
      </header>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_300px]">
        <div className="min-w-0 space-y-5">
          <Card className="p-6">
            <Markdown text={entry.summary} />
          </Card>

          {entry.diagrams.length > 0 && (
            <Card className="p-6">
              <div className="mb-4">
                <h2 className="font-display text-[19px] font-semibold text-[var(--text-primary)]">Diagrams</h2>
                <p className="mt-1 text-[13px] text-[var(--text-muted)]">What to sketch on the whiteboard.</p>
              </div>
              <div className="space-y-5">
                {entry.diagrams.map((diagram) => (
                  <figure
                    key={diagram.position}
                    className="border-t border-[var(--border-subtle)] pt-5 first:border-t-0 first:pt-0"
                  >
                    <figcaption className="mb-2 flex items-baseline gap-2.5">
                      <span className="rounded-md border border-[var(--tag-border)] bg-[var(--tag-bg)] px-1.5 py-0.5 font-mono text-[11px] font-bold text-[var(--accent-text)]">
                        {String(diagram.position + 1).padStart(2, "0")}
                      </span>
                      <span className="text-[14px] font-semibold text-[var(--text-primary)]">{diagram.title}</span>
                    </figcaption>
                    {diagram.format === "mermaid" && diagram.source ? (
                      <MermaidDiagram
                        source={diagram.source}
                        diagramId={`${entry.slug}-${diagram.position}`}
                      />
                    ) : (
                      <div dangerouslySetInnerHTML={{ __html: diagram.html }} />
                    )}
                    {diagram.caption && (
                      <p className="mt-2.5 text-[12.5px] text-[var(--text-muted)]">{diagram.caption}</p>
                    )}
                  </figure>
                ))}
              </div>
            </Card>
          )}

          {entry.sections.map((section) =>
            section.variant === "callout" ? (
              <div
                key={section.position}
                className="rounded-2xl border border-[var(--banner-green-border)] bg-[var(--banner-green-bg)] p-5"
              >
                <h2 className="mb-2 text-[12px] font-bold uppercase tracking-[0.06em] text-[var(--accent-text)]">
                  {section.title}
                </h2>
                <Markdown text={section.body} />
              </div>
            ) : (
              <Card key={section.position} className="p-6">
                <h2 className="mb-3 font-display text-[19px] font-semibold text-[var(--text-primary)]">
                  {section.title}
                </h2>
                <Markdown text={section.body} />
              </Card>
            ),
          )}

          {entry.videoUrl && (
            <Card className="p-5">
              <a
                href={entry.videoUrl}
                target="_blank"
                rel="noreferrer noopener"
                className="flex items-center gap-4 rounded-xl border border-dashed border-[var(--border-strong)] bg-[var(--bg-sunken)] p-4 transition hover:border-[var(--accent-text)]"
              >
                <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-[var(--logo-bg)] text-[var(--accent-text)]">
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                    <path d="M8 5v14l11-7z" />
                  </svg>
                </span>
                <span className="text-[13px] text-[var(--text-muted)]">
                  <strong className="mb-0.5 block text-[14px] font-semibold text-[var(--text-primary)]">
                    {entry.videoTitle || "Video walkthrough"}
                  </strong>
                  Opens on YouTube
                </span>
              </a>
            </Card>
          )}
        </div>

        <aside className="min-w-0 space-y-4">
          {entry.attributes.length > 0 && (
            <Card className="p-5">
              <h2 className="mb-3 font-display text-[15px] font-semibold text-[var(--text-primary)]">Quick facts</h2>
              <dl className="space-y-2.5">
                {entry.attributes.map((attribute) => (
                  <div
                    key={attribute.label}
                    className="flex justify-between gap-3 border-b border-[var(--border-subtle)] pb-2 text-[13px] last:border-b-0 last:pb-0"
                  >
                    <dt className="text-[var(--text-muted)]">{attribute.label}</dt>
                    <dd className="text-right font-mono text-[var(--text-primary)]">{attribute.value}</dd>
                  </div>
                ))}
              </dl>
            </Card>
          )}

          {related.length > 0 && (
            <Card className="p-5">
              <h2 className="mb-3 font-display text-[15px] font-semibold text-[var(--text-primary)]">
                More in {entry.categoryTitle}
              </h2>
              <div className="flex flex-col gap-0.5">
                {related.map((item) => (
                  <Link
                    key={item.slug}
                    to={`/system-design/${item.slug}`}
                    className="rounded-lg px-2 py-1.5 text-[13.5px] text-[var(--text-secondary)] transition hover:bg-[var(--bg-raised)] hover:text-[var(--accent-text)]"
                  >
                    {item.name}
                  </Link>
                ))}
              </div>
            </Card>
          )}
        </aside>
      </div>
    </div>
  );
}
