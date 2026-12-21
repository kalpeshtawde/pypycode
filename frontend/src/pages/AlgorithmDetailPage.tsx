import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import { api } from "../utils/api";
import { useSEO } from "../hooks/useSEO";
import { getAlgorithmMetadata } from "../utils/seo";
import type { AlgorithmDetail, AlgorithmSummary } from "../types";

const toneClass = (tone: string | null) => {
  if (tone === "good") return "text-[var(--diff-easy-text)]";
  if (tone === "bad") return "text-[var(--diff-hard-text)]";
  return "text-[var(--diff-medium-text)]";
};

function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <div
      className={`rounded-2xl border border-[var(--border-default)] bg-[var(--bg-surface)] shadow-sm ${className}`}
    >
      {children}
    </div>
  );
}

function SectionTitle({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <div className="mb-4">
      <h2 className="font-display text-[19px] font-semibold text-[var(--text-primary)]">{title}</h2>
      {subtitle && <p className="mt-1 text-[13px] text-[var(--text-muted)]">{subtitle}</p>}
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
        ol: ({ children }) => <ol className="mb-3 list-decimal pl-5 text-[var(--text-secondary)]">{children}</ol>,
        li: ({ children }) => <li className="mb-1 text-[14.5px]">{children}</li>,
        h3: ({ children }) => (
          <h3 className="mb-2 mt-5 text-[15px] font-semibold text-[var(--text-primary)] first:mt-0">{children}</h3>
        ),
      }}
    >
      {text}
    </ReactMarkdown>
  );
}

export default function AlgorithmDetailPage() {
  const { slug } = useParams<{ slug: string }>();
  const [entry, setEntry] = useState<AlgorithmDetail | null>(null);
  const [siblings, setSiblings] = useState<AlgorithmSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);

    api
      .get<AlgorithmDetail>(`/algorithms/${slug}`)
      .then((data) => {
        if (!active) return;
        setEntry(data);
      })
      .catch(() => {
        if (!active) return;
        setError("That entry does not exist.");
        setEntry(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    api
      .get<AlgorithmSummary[]>("/algorithms/")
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
        ? getAlgorithmMetadata({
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
    return (
      <div className="mx-auto max-w-6xl px-6 py-10 text-[var(--text-muted)]">Loading…</div>
    );
  }

  if (error || !entry) {
    return (
      <div className="mx-auto max-w-6xl px-6 py-10">
        <p className="text-[var(--text-secondary)]">{error ?? "Not found."}</p>
        <Link to="/algorithms" className="mt-4 inline-block text-[var(--accent-text)]">
          ← Back to the library
        </Link>
      </div>
    );
  }

  const heroBadges = entry.complexities.slice(0, 3);

  return (
    <div className="mx-auto max-w-6xl px-6 py-8">
      <nav className="flex flex-wrap items-center gap-2 text-[13px] text-[var(--text-muted)]">
        <Link to="/algorithms" className="hover:text-[var(--accent-text)]">Algorithms</Link>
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
        <div className="mt-4 flex flex-wrap gap-2">
          {heroBadges.map((item) => (
            <span
              key={item.label}
              className="rounded-full border border-[var(--border-default)] bg-[var(--bg-surface)] px-2.5 py-1 font-mono text-[12px]"
            >
              <span className="text-[var(--text-faint)]">{item.label} </span>
              <span className={toneClass(item.tone)}>{item.value}</span>
            </span>
          ))}
        </div>
      </header>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_300px]">
        <div className="min-w-0 space-y-5">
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

          <Card className="p-6">
            <SectionTitle title="Definition" />
            <Markdown text={entry.definition} />
          </Card>

          {entry.notes && (
            <Card className="p-6">
              <SectionTitle title="Why it works" subtitle="The reasoning behind the algorithm, and where it breaks." />
              <Markdown text={entry.notes} />
            </Card>
          )}

          {entry.diagrams.length > 0 && (
            <Card className="p-6">
              <SectionTitle title="How it works" subtitle="Worked example, step by step." />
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
                    <div dangerouslySetInnerHTML={{ __html: diagram.html }} />
                    {diagram.caption && (
                      <p className="mt-2.5 text-[12.5px] text-[var(--text-muted)]">{diagram.caption}</p>
                    )}
                  </figure>
                ))}
              </div>
            </Card>
          )}

          {entry.steps.length > 0 && (
            <Card className="p-6">
              <SectionTitle title="Steps" subtitle="What the algorithm does, in order." />
              <ol className="relative space-y-4 border-l border-[var(--border-default)] pl-6">
                {entry.steps.map((step) => (
                  <li key={step.position} className="relative">
                    <span className="absolute -left-[34px] grid h-6 w-6 place-items-center rounded-lg border border-[var(--tag-border)] bg-[var(--tag-bg)] font-mono text-[11px] font-bold text-[var(--accent-text)]">
                      {step.position + 1}
                    </span>
                    <p className="text-[14px] font-semibold text-[var(--text-primary)]">{step.title}</p>
                    <p className="mt-0.5 text-[13.5px] text-[var(--text-secondary)]">{step.detail}</p>
                  </li>
                ))}
              </ol>
            </Card>
          )}

          <Card className="p-6">
            <SectionTitle title="Python example" subtitle="Standard library only unless noted." />
            <div className="overflow-hidden rounded-xl border border-[rgba(148,163,184,0.18)] bg-[#0f172a]">
              <div className="flex items-center gap-2 border-b border-[rgba(148,163,184,0.16)] px-3.5 py-2 font-mono text-[11.5px] tracking-[0.03em] text-slate-400">
                <span className="h-2.5 w-2.5 rounded-full bg-[#f87171]" />
                <span className="h-2.5 w-2.5 rounded-full bg-[#fbbf24]" />
                <span className="h-2.5 w-2.5 rounded-full bg-[#34d399]" />
                <span className="ml-1.5">{entry.slug.replace(/-/g, "_")}.py</span>
              </div>
              <pre className="overflow-x-auto p-4">
                <code className="font-mono text-[12.8px] leading-[1.7] text-slate-200">
                  {entry.pythonExample}
                </code>
              </pre>
            </div>
          </Card>

          <Card className="p-6">
            <SectionTitle title="Big-O complexity" />
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-[13.5px]">
                <thead>
                  <tr>
                    <th className="border-b border-[var(--border-subtle)] px-3 py-2 text-left text-[11px] font-bold uppercase tracking-[0.06em] text-[var(--text-faint)]">
                      Case
                    </th>
                    <th className="border-b border-[var(--border-subtle)] px-3 py-2 text-left text-[11px] font-bold uppercase tracking-[0.06em] text-[var(--text-faint)]">
                      Cost
                    </th>
                    <th className="border-b border-[var(--border-subtle)] px-3 py-2 text-left text-[11px] font-bold uppercase tracking-[0.06em] text-[var(--text-faint)]">
                      Why
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {entry.complexities.map((item) => (
                    <tr key={item.label}>
                      <td className="border-b border-[var(--border-subtle)] px-3 py-2.5 text-[var(--text-muted)]">
                        {item.label}
                      </td>
                      <td className={`whitespace-nowrap border-b border-[var(--border-subtle)] px-3 py-2.5 font-mono font-semibold ${toneClass(item.tone)}`}>
                        {item.value}
                      </td>
                      <td className="border-b border-[var(--border-subtle)] px-3 py-2.5 text-[var(--text-secondary)]">
                        {item.note}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          {(entry.whenToUse.length > 0 || entry.whenNotToUse.length > 0) && (
            <Card className="p-6">
              <SectionTitle title="When to use it" />
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-xl border border-[var(--border-default)] bg-[var(--bg-sunken)] p-4">
                  <h3 className="mb-2 text-[11.5px] font-bold uppercase tracking-[0.06em] text-[var(--diff-easy-text)]">
                    Good fit
                  </h3>
                  <ul className="list-disc space-y-1.5 pl-4 text-[13.5px] text-[var(--text-secondary)]">
                    {entry.whenToUse.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>
                <div className="rounded-xl border border-[var(--border-default)] bg-[var(--bg-sunken)] p-4">
                  <h3 className="mb-2 text-[11.5px] font-bold uppercase tracking-[0.06em] text-[var(--diff-hard-text)]">
                    Avoid when
                  </h3>
                  <ul className="list-disc space-y-1.5 pl-4 text-[13.5px] text-[var(--text-secondary)]">
                    {entry.whenNotToUse.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>
              </div>
              {entry.interviewNote && (
                <div className="mt-4 rounded-xl border border-[var(--banner-green-border)] bg-[var(--banner-green-bg)] p-3.5 text-[13px] text-[var(--text-secondary)]">
                  <strong className="font-semibold text-[var(--text-primary)]">Interview note. </strong>
                  {entry.interviewNote}
                </div>
              )}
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
                    to={`/algorithms/${item.slug}`}
                    className="flex items-center justify-between gap-2 rounded-lg px-2 py-1.5 text-[13.5px] text-[var(--text-secondary)] transition hover:bg-[var(--bg-raised)] hover:text-[var(--accent-text)]"
                  >
                    <span>{item.name}</span>
                    <span className="font-mono text-[10.5px] text-[var(--text-faint)]">
                      {item.complexities[0]?.value ?? ""}
                    </span>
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
