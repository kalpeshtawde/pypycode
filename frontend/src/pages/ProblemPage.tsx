import { useEffect, useState, useCallback, useMemo, useRef } from "react";
import { Link, useParams, useNavigate, useSearchParams, useLocation } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import MermaidDiagram from "../components/MermaidDiagram";
import { api } from "../utils/api";
import { useAuthStore } from "../hooks/useAuth";
import { useSEO } from "../hooks/useSEO";
import {
  getProblemMetadata,
  createProblemStructuredData,
  createBreadcrumbStructuredData,
  SITE_URL,
} from "../utils/seo";
import CodeMirrorEditor from "../components/CodeMirrorEditor";
import type { Problem, Project, Submission, TestCase } from "../types";

const TREE_NODE_DEF = `class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right`;

const LIST_NODE_DEF = `class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next`;

const STATUS_LABEL: Record<string, string> = {
  pending: "Queued…",
  running: "Running…",
  accepted: "Accepted",
  wrong_answer: "Wrong Answer",
  time_limit: "Time Limit Exceeded",
  runtime_error: "Runtime Error",
};

const VIM_MODE_STORAGE_KEY = "pypycode:vimMode";
const FONT_SIZE_STORAGE_KEY = "pypycode:fontSize";

type TestCaseRow = {
  index: number;
  passed: boolean;
  input?: string;
  expected?: string;
  got?: string;
  message?: string;
  output?: string;
};

type ProblemSubmissionRow = {
  id: number;
  status: Submission["status"];
  passedTests: number;
  totalTests: number;
  runtimeMs: number | null;
  memoryKb: number | null;
  code: string;
  createdAt: string;
};

function extractPerTestOutputs(errorOutput: string | null | undefined): string[] {
  if (!errorOutput) return [];

  const match = errorOutput.match(/PerTestOutputs:\n([\s\S]*?)(?=\n(?:Output:|Errors:)|$)/i);
  if (!match?.[1]) return [];

  try {
    const parsed = JSON.parse(match[1].trim());
    if (!Array.isArray(parsed)) return [];
    return parsed.map((value) => (typeof value === "string" ? value : ""));
  } catch {
    return [];
  }
}

function extractFailedCases(errorOutput: string | null | undefined): Array<{
  case: number;
  expected?: unknown;
  got?: unknown;
  error?: unknown;
}> {
  if (!errorOutput) return [];

  const match = errorOutput.match(/FailedCases:\n([\s\S]*?)(?=\n(?:PerTestOutputs:|Output:|Errors:)|$)/i);
  if (!match?.[1]) return [];

  try {
    const parsed = JSON.parse(match[1].trim());
    if (!Array.isArray(parsed)) return [];
    return parsed.filter((item): item is { case: number; expected?: unknown; got?: unknown; error?: unknown } => {
      return typeof item === "object" && item !== null && typeof (item as { case?: unknown }).case === "number";
    });
  } catch {
    return [];
  }
}

function buildTestCaseRows(submission: Submission, testCases?: TestCase[]): TestCaseRow[] {
  const total = Math.max(submission.totalTests || 0, 0);
  if (!total) return [];
  const perTestOutputs = extractPerTestOutputs(submission.errorOutput);
  const failedCases = extractFailedCases(submission.errorOutput);
  
  // Create map of serialNumber -> input for lookup
  const inputByIndex = new Map<number, string>();
  if (testCases) {
    for (const tc of testCases) {
      inputByIndex.set(tc.serialNumber + 1, tc.input); // +1 because test rows are 1-indexed
    }
  }

  type CaseEntry = Omit<TestCaseRow, "index" | "passed"> & { isPassed: boolean };
  const failedByIndex = new Map<number, CaseEntry>();
  for (const failedCase of failedCases) {
    const message =
      typeof failedCase.error === "string"
        ? failedCase.error
        : failedCase.error != null
          ? String(failedCase.error)
          : undefined;

    failedByIndex.set(failedCase.case, {
      isPassed: (failedCase as { passed?: boolean }).passed === true,
      expected: failedCase.expected !== undefined ? String(failedCase.expected) : undefined,
      got: failedCase.got !== undefined ? String(failedCase.got) : undefined,
      message,
    });
  }

  // Extract only the Errors: section for parsing (ignore the Output: section)
  const errorsSection = submission.errorOutput?.match(/Errors:\n([\s\S]*)$/i);
  const rawDetails = errorsSection ? errorsSection[1].trim() : "";
  const globalErrorDetails = submission.errorOutput?.trim() || "";
  const lines = rawDetails.split("\n");
  let currentIndex: number | null = null;
  let currentChunk: string[] = [];

  const commitChunk = () => {
    if (currentIndex == null) return;
    const chunk = currentChunk.join("\n").trim();
    if (!chunk) return;

    const expectedGotMatch = chunk.match(/^expected\s+(.+),\s*got\s+(.+)$/is);
    if (expectedGotMatch) {
      failedByIndex.set(currentIndex, {
        isPassed: false,
        expected: expectedGotMatch[1].trim(),
        got: expectedGotMatch[2].trim(),
      });
      return;
    }

    failedByIndex.set(currentIndex, { isPassed: false, message: chunk });
  };

  for (const line of lines) {
    const testStart = line.match(/^Test\s+(\d+):\s*(.*)$/i);
    if (testStart) {
      commitChunk();
      currentIndex = Number(testStart[1]);
      currentChunk = [testStart[2] || ""];
      continue;
    }

    if (currentIndex != null) {
      currentChunk.push(line);
    }
  }
  commitChunk();

  const shouldFallbackToCountBasedStatus =
    failedByIndex.size === 0 &&
    !["accepted", "pending", "running"].includes(submission.status);
  const safePassedCount = Math.max(0, Math.min(submission.passedTests || 0, total));

  const rows: TestCaseRow[] = [];
  for (let index = 1; index <= total; index += 1) {
    const parsedCase = failedByIndex.get(index);
    const passed = parsedCase
      ? parsedCase.isPassed
      : shouldFallbackToCountBasedStatus
        ? index <= safePassedCount
        : true;

    rows.push({
      index,
      passed,
      input: inputByIndex.get(index),
      expected: parsedCase?.expected,
      got: parsedCase?.got,
      message:
        parsedCase?.message ||
        (!passed && shouldFallbackToCountBasedStatus
          ? (rawDetails || globalErrorDetails || undefined)
          : undefined),
      output: perTestOutputs[index - 1],
    });
  }

  return rows;
}

function DataStructuresPanel({ showTree, showLinkedList, fontSize }: { showTree: boolean; showLinkedList: boolean; fontSize: number }) {
  const [expanded, setExpanded] = useState(false);

  const defs = [
    ...(showTree ? [TREE_NODE_DEF] : []),
    ...(showLinkedList ? [LIST_NODE_DEF] : []),
  ];

  return (
    <div style={{ borderBottom: '1px solid var(--border-default)', backgroundColor: 'var(--bg-sunken)' }}>
      <button
        onClick={() => setExpanded(e => !e)}
        style={{
          width: '100%',
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          padding: '5px 14px',
          background: 'none',
          border: 'none',
          cursor: 'pointer',
          fontSize: '11px',
          fontWeight: 600,
          color: 'var(--text-muted)',
          fontFamily: 'inherit',
          textAlign: 'left',
        }}
      >
        <span style={{ fontSize: '9px', transition: 'transform 0.15s', display: 'inline-block', transform: expanded ? 'rotate(90deg)' : 'rotate(0deg)' }}>▶</span>
        Available classes: {[showTree && 'TreeNode', showLinkedList && 'ListNode'].filter(Boolean).join(', ')}
      </button>
      {expanded && (
        <div style={{ padding: '0 14px 10px', display: 'flex', gap: '16px', flexWrap: 'wrap' }}>
          {defs.map((def, i) => (
            <pre
              key={i}
              style={{
                margin: 0,
                padding: '8px 12px',
                backgroundColor: 'var(--bg-raised)',
                border: '1px solid var(--border-default)',
                borderRadius: '6px',
                fontSize: `${fontSize}px`,
                fontFamily: "'JetBrains Mono', monospace",
                color: 'var(--text-secondary)',
                lineHeight: 1.6,
                whiteSpace: 'pre',
              }}
            >
              {def}
            </pre>
          ))}
        </div>
      )}
    </div>
  );
}

const codeStorageKey = (slug: string, practice: boolean) =>
  practice ? `pypycode:playground:${slug}` : `pypycode:code:${slug}`;

export default function ProblemPage({ practice = false }: { practice?: boolean }) {
  const { slug } = useParams<{ slug: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const { token } = useAuthStore();
  const navigate = useNavigate();
  const location = useLocation();
  const authLink = `/auth?redirect=${encodeURIComponent(`${location.pathname}${location.search}`)}`;

  const [problem, setProblem] = useState<Problem | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>(
    () => searchParams.get("projectId") ?? ""
  );
  const [code, setCode] = useState("");
  const codeLoadedRef = useRef(false);
  const saveTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [submission, setSubmission] = useState<Submission | null>(null);
  const [problemSubmissions, setProblemSubmissions] = useState<ProblemSubmissionRow[]>([]);
  const [running, setRunning] = useState(false);
  const [runningAll, setRunningAll] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [myTags, setMyTags] = useState<string[]>([]);
  const [tagInput, setTagInput] = useState("");
  const [tagBusy, setTagBusy] = useState(false);
  const [lastSuccessfulRunCode, setLastSuccessfulRunCode] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"description" | "submissions">("description");
  const [fontSize, setFontSize] = useState<number>(() => {
    try {
      const raw = localStorage.getItem(FONT_SIZE_STORAGE_KEY);
      if (!raw) return 15;
      const parsed = Number(raw);
      if (!Number.isFinite(parsed)) return 15;
      return Math.min(24, Math.max(12, Math.round(parsed)));
    } catch {
      return 15;
    }
  });
  const [vimMode, setVimMode] = useState<boolean>(() => {
    try {
      return localStorage.getItem(VIM_MODE_STORAGE_KEY) === "1";
    } catch {
      return false;
    }
  });
  const [toastMessage, setToastMessage] = useState<string | null>(null);
  const [expandedTest, setExpandedTest] = useState<number | null>(null);
  const [isFavorite, setIsFavorite] = useState(false);
  const [isCheckingFavorite, setIsCheckingFavorite] = useState(false);
  const [tagPatterns, setTagPatterns] = useState<Record<string, string>>({});
  const [hoveredTag, setHoveredTag] = useState<string | null>(null);

  const seoMetadata = useMemo(() => (problem ? getProblemMetadata(problem) : null), [problem]);
  const seoStructuredData = useMemo(
    () =>
      problem
        ? [
            createProblemStructuredData(problem),
            createBreadcrumbStructuredData([
              { name: "Home", url: SITE_URL },
              { name: "Problems", url: `${SITE_URL}/problems` },
              { name: problem.title, url: `${SITE_URL}/problems/${problem.slug}` },
            ]),
          ]
        : null,
    [problem]
  );
  useSEO(seoMetadata, seoStructuredData);

  useEffect(() => {
    if (!slug) return;
    codeLoadedRef.current = false;
    api.get<Problem>(`/problems/${slug}`).then((p) => {
      setProblem(p);
      // Load saved code from localStorage, or fall back to starter code
      if (practice) {
        // The playground always starts blank and persists nothing.
        setCode("");
      } else {
        const savedCode = localStorage.getItem(codeStorageKey(p.slug, practice));
        setCode(savedCode || p.starterCode);
      }
      codeLoadedRef.current = true;
    });
  }, [slug]);

  useEffect(() => {
    api.get<Record<string, string>>("/tag-patterns/")
      .then(setTagPatterns)
      .catch(() => setTagPatterns({}));
  }, []);

  useEffect(() => {
    if (!problem?.id || !token) {
      setIsFavorite(false);
      return;
    }
    setIsCheckingFavorite(true);
    api.get<{ isFavorite: boolean }>(`/favorites/check/${problem.id}`, token)
      .then((data) => setIsFavorite(data.isFavorite))
      .catch(() => setIsFavorite(false))
      .finally(() => setIsCheckingFavorite(false));
  }, [problem?.id, token]);

  useEffect(() => {
    try {
      localStorage.setItem(VIM_MODE_STORAGE_KEY, vimMode ? "1" : "0");
    } catch {
      // no-op if storage unavailable
    }
  }, [vimMode]);

  useEffect(() => {
    try {
      localStorage.setItem(FONT_SIZE_STORAGE_KEY, String(fontSize));
    } catch {
      // no-op if storage unavailable
    }
  }, [fontSize]);

  useEffect(() => {
    if (!token) {
      setProjects([]);
      setSelectedProjectId("");
      return;
    }

    api.get<Project[]>("/projects/", token)
      .then((data) => {
        const sorted = [...data].sort((a, b) => {
          if (a.isDefault === b.isDefault) {
            return a.name.localeCompare(b.name);
          }
          return a.isDefault ? -1 : 1;
        });
        setProjects(sorted);
        setSelectedProjectId((current) => {
          if (current && sorted.some((project) => project.id === current)) {
            return current;
          }
          const fromUrl = searchParams.get("projectId") ?? "";
          if (fromUrl && sorted.some((project) => project.id === fromUrl)) {
            return fromUrl;
          }
          const defaultProject = sorted.find((project) => project.isDefault) ?? sorted[0];
          return defaultProject?.id ?? "";
        });
      })
      .catch(() => {
        setProjects([]);
      });
  }, [token, searchParams]);

  useEffect(() => {
    const params = new URLSearchParams(searchParams);
    if (selectedProjectId) {
      params.set("projectId", selectedProjectId);
    } else {
      params.delete("projectId");
    }
    if (params.toString() !== searchParams.toString()) {
      setSearchParams(params, { replace: true });
    }
  }, [selectedProjectId, searchParams, setSearchParams]);

  useEffect(() => {
    if (!slug || !problem) return;
    if (!token) {
      setSubmission(null);
      setProblemSubmissions([]);
      // Only reset code if we haven't loaded from localStorage yet
      if (!codeLoadedRef.current) {
        setCode(problem.starterCode);
      }
      return;
    }

    const suffix = selectedProjectId
      ? `?projectId=${encodeURIComponent(selectedProjectId)}`
      : "";
    api.get<Array<{ id: number; status: string; passedTests: number; totalTests: number; runtimeMs: number | null; memoryKb: number | null; code: string; createdAt: string }>>(
      `/submissions/problem/${slug}${suffix}`,
      token
    )
      .then((submissions) => {
        setProblemSubmissions(submissions as ProblemSubmissionRow[]);
        if (submissions.length > 0) {
          const latestSubmission = submissions[0];
          setSubmission({
            id: latestSubmission.id,
            status: latestSubmission.status as any,
            passedTests: latestSubmission.passedTests,
            totalTests: latestSubmission.totalTests,
            runtimeMs: latestSubmission.runtimeMs,
            memoryKb: latestSubmission.memoryKb,
            errorOutput: null,
            createdAt: latestSubmission.createdAt,
          });
          setCode(latestSubmission.code);
          setLastSuccessfulRunCode(null);
          return;
        }

        setSubmission(null);
        setProblemSubmissions([]);
        if (!codeLoadedRef.current) {
          setCode(problem.starterCode);
        }
        setLastSuccessfulRunCode(null);
      })
      .catch(() => {
        setSubmission(null);
        setProblemSubmissions([]);
        if (!codeLoadedRef.current) {
          setCode(problem.starterCode);
        }
        setLastSuccessfulRunCode(null);
      });
  }, [slug, token, selectedProjectId, problem]);

  const poll = useCallback((id: number) => {
    const interval = setInterval(async () => {
      try {
        const sub = await api.get<Submission>(`/submissions/${id}`, token);
        setSubmission(sub);
        if (sub.status !== "pending" && sub.status !== "running") {
          clearInterval(interval);
          setSubmitting(false);
        }
      } catch {
        clearInterval(interval);
        setSubmitting(false);
      }
    }, 1200);
    return () => clearInterval(interval);
  }, [token]);

  const handleRun = async (runAll: boolean = false) => {
    if (!token) { navigate(authLink); return; }
    if (!problem) return;
    if (runAll) setRunningAll(true); else setRunning(true);
    setSubmission(null);
    setLastSuccessfulRunCode(null);
    try {
      const result = await api.post<{
        status: Submission["status"];
        passedTests: number;
        totalTests: number;
        runtimeMs: number | null;
        memoryKb: number | null;
        errorOutput: string | null;
      }>(
        practice ? "/submissions/practice" : "/submissions/run",
        practice
          ? { problemSlug: problem.slug, code, runAll }
          : { problemSlug: problem.slug, code, projectId: selectedProjectId || undefined, runAll },
        token
      );

      setSubmission({
        id: 0,
        status: result.status,
        passedTests: result.passedTests,
        totalTests: result.totalTests,
        runtimeMs: result.runtimeMs,
        memoryKb: result.memoryKb,
        errorOutput: result.errorOutput,
        createdAt: new Date().toISOString(),
      });

      // Submitting requires every test case to have passed, so only a full
      // "Run All" (not the quick single-case "Run") can unlock it.
      if (runAll && result.status === "accepted") {
        setLastSuccessfulRunCode(code);
      }
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : "Run failed");
    } finally {
      if (runAll) setRunningAll(false); else setRunning(false);
    }
  };

  const handleSubmit = async () => {
    if (!token) { navigate(authLink); return; }
    if (!problem) return;
    if (lastSuccessfulRunCode !== code) return;
    setSubmitting(true);
    setSubmission(null);
    try {
      const { id } = await api.post<{ id: number }>(
        "/submissions/",
        { problemSlug: problem.slug, code, projectId: selectedProjectId || undefined },
        token
      );
      setSubmission({ id, status: "pending", passedTests: 0, totalTests: 0, runtimeMs: null, memoryKb: null, errorOutput: null, createdAt: new Date().toISOString() });
      poll(id);
    } catch (e: unknown) {
      setSubmitting(false);
      alert(e instanceof Error ? e.message : "Submission failed");
    }
  };

  const handleAddTag = async () => {
    const tag = tagInput.trim();
    if (!tag || !token || !problem) return;
    setTagBusy(true);
    try {
      const res = await api.post<{ tag: string; created: boolean }>(
        "/collections/",
        { problemSlug: problem.slug, tag },
        token
      );
      setMyTags((prev) => (prev.includes(res.tag) ? prev : [...prev, res.tag].sort()));
      setTagInput("");
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : "Could not add tag");
    } finally {
      setTagBusy(false);
    }
  };

  const handleRemoveTag = async (tag: string) => {
    if (!token || !problem) return;
    try {
      await api.delete(`/collections/${encodeURIComponent(tag)}/${problem.slug}`, token);
      setMyTags((prev) => prev.filter((item) => item !== tag));
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : "Could not remove tag");
    }
  };

  useEffect(() => {
    if (!token || !problem) {
      setMyTags([]);
      return;
    }
    api
      .get<string[]>(`/collections/for-problem/${problem.slug}`, token)
      .then(setMyTags)
      .catch(() => setMyTags([]));
  }, [token, problem?.slug]);

  useEffect(() => {
    if (!problem || !token || practice) return;
    if (new URLSearchParams(window.location.search).get("loadSolution") !== "1") return;
    api
      .get<Array<{ code: string }>>(`/submissions/problem/${problem.slug}`, token)
      .then((subs) => {
        const latest = subs.find((sub) => sub.code);
        if (latest) {
          setCode(latest.code);
          localStorage.setItem(codeStorageKey(problem.slug, practice), latest.code);
        }
      })
      .catch(() => undefined);
  }, [problem?.slug, token]);

  const handleToggleFavorite = async () => {
    if (!token) { navigate(authLink); return; }
    if (!problem || isCheckingFavorite) return;

    try {
      if (isFavorite) {
        await api.delete(`/favorites/${problem.id}`, token);
        setIsFavorite(false);
        setToastMessage("Removed from favorites");
      } else {
        await api.post("/favorites/", { problemId: problem.id }, token);
        setIsFavorite(true);
        setToastMessage("Added to favorites");
      }
      setTimeout(() => setToastMessage(null), 2500);
    } catch (e: unknown) {
      setToastMessage(e instanceof Error ? e.message : "Failed to update favorite");
      setTimeout(() => setToastMessage(null), 2500);
    }
  };

  const testRows = useMemo(() => (submission ? buildTestCaseRows(submission, problem?.testCases) : []), [submission, problem?.testCases]);

  useEffect(() => {
    if (!submission || testRows.length === 0) {
      setExpandedTest(null);
      return;
    }
    // A quick "Run" executes a single case, so open its details immediately.
    if (testRows.length === 1) {
      setExpandedTest(testRows[0].index);
      return;
    }
    // Otherwise open the first failing case so the reason is visible.
    const firstFailure = testRows.find((row) => !row.passed);
    setExpandedTest(firstFailure ? firstFailure.index : null);
  }, [submission?.id, submission?.status, submission?.createdAt, testRows]);

  if (!problem) {
    return <div className="flex items-center justify-center h-64 text-slate-600 dark:text-slate-400 font-mono">Loading…</div>;
  }

  const statusOk = submission?.status === "accepted";
  const statusDone = submission && !["pending", "running"].includes(submission.status);
  const canSubmit = !running && !runningAll && !submitting && !!lastSuccessfulRunCode && lastSuccessfulRunCode === code;

  return (
    <div className="flex flex-col lg:h-[calc(100vh-64px)] bg-slate-50 dark:bg-slate-900 relative lg:overflow-hidden">
      <div className="sticky lg:fixed top-16 left-0 right-0 flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-3 sm:px-4 py-2.5 sm:py-3 z-40">
        <div className="flex items-center">
          {(["description", "submissions"] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-5 py-2.5 text-sm font-body capitalize transition-colors border-b-2 ${
                activeTab === tab
                  ? "border-accent text-slate-900 dark:text-slate-100"
                  : "border-transparent text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {practice ? (
            <span className="px-3 py-1.5 text-sm font-mono rounded-lg border border-violet-300 dark:border-violet-500/40 bg-violet-50 dark:bg-violet-500/10 text-violet-700 dark:text-violet-300">
              Playground
            </span>
          ) : (
          <select
            value={selectedProjectId}
            onChange={(e) => setSelectedProjectId(e.target.value)}
            disabled={!token || projects.length === 0 || submitting}
            className="px-3 py-1.5 text-sm font-mono border border-emerald-200 dark:border-emerald-500/30 rounded-lg bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300 focus:outline-none focus:ring-2 focus:ring-emerald-500 disabled:bg-slate-100 disabled:text-slate-400 min-w-0 flex-1 sm:flex-none sm:min-w-[190px]"
          >
            {!token && <option value="">Sign in to select project</option>}
            {token && projects.length === 0 && <option value="">No projects</option>}
            {projects.map((project) => (
              <option key={project.id} value={project.id}>
                {project.name}
              </option>
            ))}
          </select>
          )}

          <button
            onClick={() => {
              if (practice) {
                setCode("");
                setToastMessage("Playground cleared");
              } else if (problem?.starterCode) {
                setCode(problem.starterCode);
                localStorage.removeItem(codeStorageKey(problem.slug, practice));
                setToastMessage("Code reset to starter template");
                setTimeout(() => setToastMessage(null), 2500);
              }
            }}
            disabled={running || runningAll || submitting}
            className={`text-sm py-1.5 px-3 whitespace-nowrap border border-slate-300 dark:border-slate-600 rounded-lg text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-700 hover:text-slate-800 transition-colors ${(running || runningAll || submitting) ? "opacity-60 cursor-not-allowed" : ""}`}
            title="Reset to starter code"
          >
            <svg className="w-4 h-4" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
              <path fillRule="evenodd" d="M15.312 11.424a5.5 5.5 0 0 1-9.201 2.466l-.312-.311h4.274a.75.75 0 0 0 0-1.5H2.99a.75.75 0 0 0-.75.75v4.242a.75.75 0 0 0 1.5 0v-2.43l.31.31a7 7 0 0 0 11.712-3.138.75.75 0 0 0-1.449-.39ZM4.974 5.954a5.5 5.5 0 0 1 9.2-2.466l.31.31h-4.268a.75.75 0 0 0 0 1.5h7.286a.75.75 0 0 0 .75-.75V.712a.75.75 0 0 0-1.5 0v2.43l-.31-.31a7 7 0 0 0-11.712 3.138.75.75 0 0 0 1.45.391Z" clipRule="evenodd" />
            </svg>
          </button>

          <button
            onClick={() => handleRun(false)}
            disabled={running || runningAll || submitting}
            title="Run the first test case only"
            className={`btn-primary text-sm py-1.5 px-3 sm:px-4 whitespace-nowrap flex items-center gap-1.5 ${(running || runningAll || submitting) ? "opacity-60 cursor-not-allowed" : ""}`}
          >
            <svg className="w-3.5 h-3.5" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
              <path d="M6 4.75A.75.75 0 0 1 7.19 4.14l7.5 5.25a.75.75 0 0 1 0 1.22l-7.5 5.25A.75.75 0 0 1 6 15.25v-10.5Z" />
            </svg>
            {running ? "Running..." : "Run"}
          </button>

          <button
            onClick={() => handleRun(true)}
            disabled={running || runningAll || submitting}
            title="Run every test case"
            className={`text-sm py-1.5 px-3 sm:px-4 whitespace-nowrap flex items-center gap-1.5 rounded-lg border border-emerald-300 dark:border-emerald-500/40 text-emerald-700 dark:text-emerald-400 bg-white dark:bg-slate-800 hover:bg-emerald-50 transition-colors ${(running || runningAll || submitting) ? "opacity-60 cursor-not-allowed" : ""}`}
          >
            <svg className="w-3.5 h-3.5" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
              <path d="M6 4.75A.75.75 0 0 1 7.19 4.14l7.5 5.25a.75.75 0 0 1 0 1.22l-7.5 5.25A.75.75 0 0 1 6 15.25v-10.5Z" />
            </svg>
            {runningAll ? "Running..." : "Run All"}
          </button>

          {!practice && (
            <button
              onClick={() => navigate(`/playground/${problem.slug}`)}
              title="Open in the playground: run freely, nothing is saved"
              className="text-sm py-1.5 px-3 whitespace-nowrap rounded-lg border border-violet-300 dark:border-violet-500/40 text-violet-700 dark:text-violet-300 bg-white dark:bg-slate-800 hover:bg-violet-50 transition-colors"
            >
              Practice
            </button>
          )}

          {!practice && (
          <button
            onClick={handleSubmit}
            disabled={!canSubmit}
            className={`text-sm py-1.5 px-4 sm:px-5 whitespace-nowrap rounded-lg bg-indigo-600 text-white transition-colors ${canSubmit ? "hover:bg-indigo-700" : "opacity-60 cursor-not-allowed"}`}
          >
            {submitting ? (
              <span className="flex items-center gap-2">
                <svg className="w-3 h-3 animate-spin-slow" viewBox="0 0 24 24" fill="none">
                  <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" strokeDasharray="32" strokeDashoffset="12" />
                </svg>
                Submitting...
              </span>
            ) : "Submit"}
          </button>
          )}
        </div>
      </div>

      <div className="flex flex-col lg:flex-row flex-1 min-h-0 lg:pt-[62px]">
      {/* Left: Problem panel */}
      <div className="w-full lg:w-[42%] flex flex-col border-b lg:border-b-0 lg:border-r border-slate-200 dark:border-slate-700 lg:overflow-hidden bg-slate-50 dark:bg-slate-900">
        <div className="lg:overflow-y-auto flex-1 p-4 sm:p-6">
          {activeTab === "description" ? (
            <>
              {practice && (
                <div className="mb-5 rounded-xl border border-violet-200 dark:border-violet-500/30 bg-violet-50 dark:bg-violet-500/10 px-4 py-3 text-[13px] text-violet-800 dark:text-violet-200">
                  <strong className="font-semibold">Playground.</strong> Runs here are not saved and do not
                  affect your solved count or the leaderboard. Submit is disabled on purpose.
                </div>
              )}

              {/* Title + badge */}
              <div className="mb-8">
                <div className="flex items-center gap-3 mb-4">
                  <h1 className="font-black text-slate-900 dark:text-slate-100" style={{ fontSize: 'clamp(28px, 6vw, 42px)', fontWeight: 900, letterSpacing: '-0.02em' }}>
                    {problem.title}
                  </h1>
                  <button
                    onClick={handleToggleFavorite}
                    disabled={!token || isCheckingFavorite}
                    className={`p-2 rounded-full transition-all duration-200 ${
                      !token
                        ? "opacity-40 cursor-not-allowed"
                        : "hover:bg-slate-100 dark:hover:bg-slate-700 active:scale-95 cursor-pointer"
                    }`}
                    title={!token ? "Sign in to add favorites" : (isFavorite ? "Remove from favorites" : "Add to favorites")}
                  >
                    {isCheckingFavorite ? (
                      <svg className="w-8 h-8 animate-spin text-slate-400" viewBox="0 0 24 24" fill="none">
                        <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="2" strokeDasharray="32" strokeDashoffset="12" />
                      </svg>
                    ) : (
                      <svg
                        className={`w-8 h-8 transition-all duration-200 ${
                          isFavorite ? "fill-yellow-400 stroke-yellow-500" : "fill-none stroke-slate-400 hover:stroke-slate-600"
                        }`}
                        viewBox="0 0 24 24"
                        strokeWidth="1.5"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2" />
                      </svg>
                    )}
                  </button>
                </div>
                <div className="flex items-center gap-3 flex-wrap">
                  <span 
                    className="inline-flex items-center px-3.5 py-1.5 rounded-full text-white font-bold text-sm"
                    style={{
                      background: 'linear-gradient(135deg, #34D399, var(--diff-easy-text))',
                      boxShadow: '0 2px 8px rgba(16, 185, 129, 0.3)',
                      fontSize: '13px',
                      fontWeight: 700,
                      padding: '5px 14px'
                    }}
                  >
                    ✦ {problem.difficulty.charAt(0).toUpperCase() + problem.difficulty.slice(1)}
                  </span>
                  {problem.tags.map((t) => (
                    <span
                      key={t}
                      style={{ position: 'relative', display: 'inline-flex' }}
                      onMouseEnter={() => tagPatterns[t] && setHoveredTag(t)}
                      onMouseLeave={() => setHoveredTag((curr) => (curr === t ? null : curr))}
                    >
                      <Link
                        to={`/problems?tags=${encodeURIComponent(t)}${selectedProjectId ? "&projectId=" + encodeURIComponent(selectedProjectId) : ""}`}
                        className="inline-flex px-3 py-1.5 rounded-full text-sm font-semibold transition hover:brightness-95"
                        style={{
                          backgroundColor: 'var(--tag-bg)',
                          color: 'var(--accent-text)',
                          fontSize: '12px',
                          fontWeight: 600,
                          padding: '5px 13px',
                          border: '1px solid var(--tag-border)',
                          textDecoration: 'none',
                          cursor: 'pointer',
                        }}
                        title={`Show problems tagged ${t}`}
                      >
                        {t}
                      </Link>
                      {hoveredTag === t && tagPatterns[t] && (
                        <div
                          role="tooltip"
                          style={{
                            position: 'absolute',
                            top: 'calc(100% + 8px)',
                            left: 0,
                            zIndex: 50,
                            minWidth: '280px',
                            maxWidth: '360px',
                            backgroundColor: '#1E293B',
                            color: 'var(--bg-raised)',
                            fontSize: '12.5px',
                            fontWeight: 400,
                            padding: '10px 13px',
                            borderRadius: '8px',
                            boxShadow: '0 8px 24px rgba(0, 0, 0, 0.25)',
                          }}
                        >
                          <ul style={{ margin: 0, paddingLeft: '18px', lineHeight: '1.6' }}>
                            {tagPatterns[t].split('\n').filter(Boolean).map((line, i) => (
                              <li key={i}>{line}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </span>
                  ))}
                </div>
              </div>

              {token && !practice && (
                <div className="mb-5 flex flex-wrap items-center gap-2">
                  <span className="text-[11px] font-bold uppercase tracking-[0.06em] text-slate-400">My tags</span>
                  {myTags.map((tag) => (
                    <span
                      key={tag}
                      className="inline-flex items-center gap-1 rounded-full border border-emerald-200 dark:border-emerald-500/30 bg-emerald-50 dark:bg-emerald-500/10 px-2 py-0.5 text-[12px] text-emerald-700 dark:text-emerald-300"
                    >
                      {tag}
                      <button
                        onClick={() => handleRemoveTag(tag)}
                        className="text-emerald-500 hover:text-emerald-800 dark:hover:text-emerald-100"
                        title={`Remove tag ${tag}`}
                        aria-label={`Remove tag ${tag}`}
                      >
                        ×
                      </button>
                    </span>
                  ))}
                  <input
                    value={tagInput}
                    onChange={(event) => setTagInput(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === "Enter") {
                        event.preventDefault();
                        handleAddTag();
                      }
                    }}
                    placeholder="add tag, e.g. interview-prep"
                    className="w-44 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 px-2 py-1 text-[12px] text-slate-700 dark:text-slate-200"
                  />
                  <button
                    onClick={handleAddTag}
                    disabled={tagBusy || !tagInput.trim()}
                    className="rounded-lg border border-slate-300 dark:border-slate-600 px-2 py-1 text-[12px] text-slate-600 dark:text-slate-300 disabled:opacity-50"
                  >
                    {tagBusy ? "Adding…" : "Add"}
                  </button>
                  <Link to="/collections" className="text-[12px] text-emerald-700 dark:text-emerald-400 hover:underline">
                    View collections →
                  </Link>
                </div>
              )}

              {(problem.illustration || problem.illustrationSource) && (
                <div className="mb-8 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 p-4">
                  <div className="mb-3 text-[11px] font-bold uppercase tracking-[0.06em] text-slate-400">
                    Visual
                  </div>
                  {problem.illustrationFormat === "mermaid" && problem.illustrationSource ? (
                    <MermaidDiagram
                      source={problem.illustrationSource}
                      diagramId={`problem-${problem.slug}`}
                    />
                  ) : (
                    <div dangerouslySetInnerHTML={{ __html: problem.illustration ?? "" }} />
                  )}
                </div>
              )}

              {/* Problem Statement */}
              <div style={{ marginBottom: '32px' }}>
                <div className="flex items-center gap-2.5" style={{ marginBottom: '16px' }}>
                  <div 
                    style={{
                      width: '3px',
                      height: '20px',
                      backgroundColor: 'var(--diff-easy-text)',
                      borderRadius: '2px'
                    }}
                  />
                  <h2 style={{
                    fontWeight: 700,
                    fontSize: '18px',
                    color: 'var(--text-primary)',
                    margin: 0
                  }}>
                    Problem Statement
                  </h2>
                </div>
                <div 
                  className="prose prose-sm max-w-none prose-p:before:content-none prose-p:after:content-none"
                  style={{
                    fontSize: '17px',
                    lineHeight: '1.8',
                    color: 'var(--text-secondary)',
                    backgroundColor: 'var(--bg-sunken)',
                    padding: '20px',
                    borderRadius: '12px',
                    border: '1px solid var(--border-default)'
                  }}
                >
                  <style>{`
                    .prose p {
                      font-size: 17px !important;
                      line-height: 1.8 !important;
                      color: var(--text-secondary) !important;
                      margin-bottom: 12px !important;
                    }
                    .prose p:last-child {
                      margin-bottom: 0 !important;
                    }
                    .prose strong {
                      color: var(--text-primary) !important;
                      font-weight: 600 !important;
                    }
                    .prose code {
                      background-color: var(--tag-bg) !important;
                      color: var(--accent-text) !important;
                      font-weight: 600 !important;
                      border-radius: 5px !important;
                      padding: 2px 7px !important;
                      border: 1px solid var(--tag-border) !important;
                      font-family: inherit !important;
                    }
                    .prose code::before {
                      content: '' !important;
                    }
                    .prose code::after {
                      content: '' !important;
                    }
                  `}</style>
                  <ReactMarkdown>
                    {problem.description.split('\n').reduce((acc: string, line: string, idx: number, arr: string[]) => {
                      const constraintIdx = arr.findIndex((l: string) => l.toLowerCase().includes('constraint'));
                      if (constraintIdx !== -1 && idx >= constraintIdx) return acc;
                      return acc + (acc && line ? '\n' : '') + line;
                    }, '')}
                  </ReactMarkdown>
                </div>
              </div>

              {/* Constraints */}
              {(() => {
                const lines = problem.description.split('\n');
                const constraintsStartIdx = lines.findIndex((line: string) => line.toLowerCase().includes('constraint'));
                
                let constraintLines: string[] = [];
                if (constraintsStartIdx !== -1) {
                  for (let i = constraintsStartIdx + 1; i < lines.length; i++) {
                    const line = lines[i];
                    if (line.trim() === '') continue;
                    if (line.match(/^#+\s/)) break;
                    constraintLines.push(line);
                  }
                }
                
                const constraints = constraintLines
                  .filter((line: string) => line.trim() && (line.includes('`') || line.startsWith('•') || line.startsWith('-')))
                  .map((line: string) => {
                    const match = line.match(/`([^`]+)`/g);
                    return match ? match.map((m: string) => m.replace(/`/g, '')) : [line.replace(/^[•\-]\s*/, '').trim()];
                  })
                  .flat()
                  .filter((c: string, i: number, arr: string[]) => arr.indexOf(c) === i);

                return constraints.length > 0 ? (
                  <div style={{ marginBottom: '32px' }}>
                    <div className="flex items-center gap-2.5" style={{ marginBottom: '16px' }}>
                      <div 
                        style={{
                          width: '3px',
                          height: '20px',
                          backgroundColor: 'var(--diff-medium-text)',
                          borderRadius: '2px'
                        }}
                      />
                      <h2 style={{
                        fontWeight: 700,
                        fontSize: '18px',
                        color: 'var(--text-primary)',
                        margin: 0
                      }}>
                        Constraints
                      </h2>
                    </div>
                    <div style={{
                      backgroundColor: 'var(--banner-amber-bg)',
                      border: '1px solid var(--banner-amber-border)',
                      borderRadius: '12px',
                      padding: '20px',
                      display: 'grid',
                      gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
                      gap: '12px'
                    }}>
                      {constraints.map((constraint: string, i: number) => (
                        <div 
                          key={i}
                          style={{
                            backgroundColor: 'var(--bg-surface)',
                            border: '1px solid var(--banner-amber-card-border)',
                            borderRadius: '8px',
                            padding: '12px 14px',
                            fontSize: '14px',
                            color: 'var(--text-secondary)',
                            fontFamily: 'monospace',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '8px'
                          }}
                        >
                          <span style={{ color: 'var(--diff-medium-text)', fontWeight: 700 }}>•</span>
                          <span>{constraint}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : null;
              })()}

              {/* Examples */}
              <div className="mt-10 space-y-6">
                <div className="flex items-center gap-2.5" style={{ marginBottom: '24px' }}>
                  <div 
                    style={{
                      width: '3px',
                      height: '18px',
                      backgroundColor: 'var(--accent-text)',
                      borderRadius: '2px'
                    }}
                  />
                  <h3 style={{
                    fontWeight: 700,
                    fontSize: '16px',
                    color: 'var(--text-primary)',
                    margin: 0
                  }}>
                    Examples
                  </h3>
                </div>

                {problem.examples.map((ex, i) => (
                  <div 
                    key={i} 
                    style={{
                      backgroundColor: 'var(--bg-surface)',
                      borderRadius: '16px',
                      border: '1px solid var(--border-default)',
                      boxShadow: '0 4px 24px rgba(15, 23, 42, 0.07)',
                      padding: '22px'
                    }}
                  >
                    {/* Example number circle and label */}
                    <div className="flex items-center gap-3 mb-5">
                      <div
                        style={{
                          width: '34px',
                          height: '34px',
                          borderRadius: '50%',
                          background: `linear-gradient(135deg, var(--accent-text), var(--diff-easy-text))`,
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          color: 'white',
                          fontWeight: 800,
                          fontSize: '16px'
                        }}
                      >
                        {i + 1}
                      </div>
                      <span style={{
                        fontWeight: 600,
                        fontSize: '13px',
                        color: 'var(--text-faint)'
                      }}>
                        Example
                      </span>
                    </div>

                    {/* Input section */}
                    <div style={{ marginBottom: '16px' }}>
                      <div style={{
                        textTransform: 'uppercase',
                        letterSpacing: '0.08em',
                        fontSize: '11px',
                        color: 'var(--text-faint)',
                        fontWeight: 600,
                        marginBottom: '8px'
                      }}>
                        Input
                      </div>
                      <div style={{
                        backgroundColor: 'var(--tag-bg)',
                        borderLeft: '3px solid var(--accent-text)',
                        borderRadius: '10px',
                        padding: '12px 16px',
                        fontSize: '14px',
                        color: 'var(--text-primary)',
                        fontFamily: 'inherit',
                        whiteSpace: 'pre-wrap',
                        wordBreak: 'break-word'
                      }}>
                        {ex.input}
                      </div>
                    </div>

                    {/* Output section */}
                    <div style={{ marginBottom: ex.explanation ? '16px' : 0 }}>
                      <div style={{
                        textTransform: 'uppercase',
                        letterSpacing: '0.08em',
                        fontSize: '11px',
                        color: 'var(--text-faint)',
                        fontWeight: 600,
                        marginBottom: '8px'
                      }}>
                        Output
                      </div>
                      <div style={{
                        backgroundColor: 'var(--diff-easy-bg)',
                        borderLeft: '3px solid var(--diff-easy-text)',
                        borderRadius: '10px',
                        padding: '12px 16px',
                        fontSize: '14px',
                        color: 'var(--text-primary)',
                        fontFamily: 'inherit',
                        whiteSpace: 'pre-wrap',
                        wordBreak: 'break-word'
                      }}>
                        {ex.output}
                      </div>
                    </div>

                    {/* Explanation */}
                    {ex.explanation && (
                      <div style={{
                        fontStyle: 'italic',
                        fontSize: '13px',
                        color: 'var(--text-faint)',
                        marginTop: '12px',
                        paddingTop: '12px',
                        borderTop: '1px solid var(--border-default)'
                      }}>
                        <span style={{ color: 'var(--accent-text)' }}>✦ </span>
                        {ex.explanation}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </>
          ) : !token ? (
            <div className="text-center py-16 text-slate-500 dark:text-slate-400 font-mono text-sm">
              <p>Sign in to see your submissions.</p>
            </div>
          ) : problemSubmissions.length === 0 ? (
            <div className="text-center py-16 text-slate-500 dark:text-slate-400 font-mono text-sm">
              <p>No submissions yet for this problem.</p>
            </div>
          ) : (
            <div className="space-y-2">
              {problemSubmissions.map((sub) => {
                const ok = sub.status === "accepted";
                const done = !["pending", "running"].includes(sub.status);
                return (
                  <button
                    key={sub.id}
                    type="button"
                    onClick={() => {
                      setSubmission({
                        id: sub.id,
                        status: sub.status,
                        passedTests: sub.passedTests,
                        totalTests: sub.totalTests,
                        runtimeMs: sub.runtimeMs,
                        memoryKb: sub.memoryKb,
                        errorOutput: null,
                        createdAt: sub.createdAt,
                      });
                      setCode(sub.code);
                    }}
                    className="w-full text-left rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors px-3 py-2.5"
                  >
                    <div className="flex items-center justify-between gap-3">
                      <div className="flex items-center gap-2 min-w-0">
                        <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-semibold font-mono border ${
                          ok
                            ? "bg-emerald-50 dark:bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border-emerald-200 dark:border-emerald-500/30"
                            : done
                              ? "bg-red-50 dark:bg-red-500/10 text-red-700 dark:text-red-400 border-red-200 dark:border-red-500/30"
                              : "bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700"
                        }`}>
                          {STATUS_LABEL[sub.status] ?? sub.status}
                        </span>
                        <span className="text-xs font-mono text-slate-600 dark:text-slate-400">
                          {sub.passedTests}/{sub.totalTests} tests
                        </span>
                      </div>
                      <span className="text-[11px] font-mono text-slate-500 dark:text-slate-400 whitespace-nowrap">
                        {new Date(sub.createdAt).toLocaleString()}
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Right: Editor + output */}
      <div className="flex-1 flex flex-col overflow-hidden bg-slate-50 dark:bg-slate-900 min-h-[70vh] lg:min-h-0">
        {/* Editor toolbar */}
        <div 
          className="shrink-0 flex items-center border-b"
          style={{
            height: '44px',
            backgroundColor: 'var(--bg-sunken)',
            borderBottomColor: 'var(--border-default)',
            padding: '0 20px',
            gap: '20px'
          }}
        >
          <style>{`
            .font-size-slider {
              width: 100px;
              height: 4px;
              background: var(--border-default);
              border-radius: 999px;
              outline: none;
              -webkit-appearance: none;
              appearance: none;
            }
            .font-size-slider::-webkit-slider-thumb {
              -webkit-appearance: none;
              appearance: none;
              width: 14px;
              height: 14px;
              background: var(--accent-text);
              border-radius: 50%;
              cursor: pointer;
            }
            .font-size-slider::-moz-range-thumb {
              width: 14px;
              height: 14px;
              background: var(--accent-text);
              border-radius: 50%;
              cursor: pointer;
              border: none;
            }
            .vim-toggle-track {
              width: 36px;
              height: 20px;
              border-radius: 999px;
              background: var(--border-default);
              cursor: pointer;
              transition: background 200ms ease;
              position: relative;
              display: inline-flex;
              align-items: center;
            }
            .vim-toggle-track.active {
              background: var(--accent-text);
            }
            .vim-toggle-thumb {
              width: 16px;
              height: 16px;
              background: white;
              border-radius: 50%;
              box-shadow: 0 1px 3px rgba(0,0,0,0.15);
              position: absolute;
              left: 2px;
              transition: left 200ms ease;
            }
            .vim-toggle-track.active .vim-toggle-thumb {
              left: 18px;
            }
          `}</style>

          {/* Font Size Slider */}
          <div className="flex items-center gap-2">
            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)' }}>
              Font Size
            </label>
            <input
              type="range"
              min="12"
              max="24"
              step="1"
              value={fontSize}
              onChange={(e) => setFontSize(Number(e.target.value))}
              className="font-size-slider"
            />
            <div
              style={{
                backgroundColor: 'var(--tag-bg)',
                color: 'var(--accent-text)',
                fontWeight: 600,
                fontSize: '11px',
                padding: '2px 7px',
                borderRadius: '999px',
                minWidth: '35px',
                textAlign: 'center'
              }}
            >
              {fontSize}px
            </div>
          </div>

          {/* Divider */}
          <div style={{
            width: '1px',
            height: '20px',
            backgroundColor: 'var(--border-default)',
            margin: '0 4px'
          }} />

          {/* Vim Mode Toggle */}
          <div className="flex items-center gap-2">
            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)' }}>
              Vim
            </label>
            <button
              onClick={() => {
                const nextVimMode = !vimMode;
                setVimMode(nextVimMode);
                const message = nextVimMode ? 'Vim mode enabled' : 'Vim mode disabled';
                setToastMessage(message);
                setTimeout(() => setToastMessage(null), 2500);
              }}
              className={`vim-toggle-track ${vimMode ? 'active' : ''}`}
              title="Toggle Vim mode"
            >
              <div className="vim-toggle-thumb" />
            </button>
            {vimMode && (
              <div
                style={{
                  backgroundColor: 'var(--accent-text)',
                  color: 'white',
                  fontSize: '10px',
                  fontWeight: 700,
                  padding: '2px 6px',
                  borderRadius: '4px'
                }}
              >
                VIM
              </div>
            )}
          </div>
        </div>

        {/* Data Structures Reference */}
        {problem && (problem.tags?.some(t => ['tree','binary-tree','binary-search-tree'].includes(t)) || problem.tags?.some(t => t === 'linked-list')) && (
          <DataStructuresPanel
            showTree={problem.tags?.some(t => ['tree','binary-tree','binary-search-tree'].includes(t)) ?? false}
            showLinkedList={problem.tags?.some(t => t === 'linked-list') ?? false}
            fontSize={fontSize}
          />
        )}

        {/* CodeMirror Editor */}
        <div className="flex-1 overflow-auto bg-slate-50 dark:bg-slate-900">
          <CodeMirrorEditor
            value={code}
            onChange={(newCode) => {
              setCode(newCode);
              // Debounce localStorage save to avoid typing lag
              if (problem?.slug) {
                if (saveTimeoutRef.current) {
                  clearTimeout(saveTimeoutRef.current);
                }
                saveTimeoutRef.current = setTimeout(() => {
                  if (!practice) localStorage.setItem(codeStorageKey(problem.slug, practice), newCode);
                }, 500);
              }
            }}
            fontSize={fontSize}
            vimMode={vimMode}
          />
        </div>

        {/* Result panel */}
        {submission && (
          <div className="shrink-0 border-t border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 text-sm max-h-[45vh] overflow-y-auto">
            <div className="flex items-center justify-between gap-3 px-4 py-3 border-b border-slate-200 dark:border-slate-700 bg-white/75 dark:bg-slate-800/75">
              <div className="flex items-center gap-3 min-w-0">
                <span
                  className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold font-mono border ${
                    statusOk
                      ? "bg-emerald-50 dark:bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border-emerald-200 dark:border-emerald-500/30"
                      : statusDone
                        ? "bg-red-50 dark:bg-red-500/10 text-red-700 dark:text-red-400 border-red-200 dark:border-red-500/30"
                        : "bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700"
                  }`}
                >
                  {statusOk ? "✓" : statusDone ? "✗" : "•"}&nbsp;
                  {STATUS_LABEL[submission.status] ?? submission.status}
                </span>
                <span className="text-slate-600 dark:text-slate-400 font-mono text-xs">
                  {submission.passedTests}/{submission.totalTests} tests passed
                </span>
              </div>
              <span className="text-slate-500 dark:text-slate-400 font-mono text-xs whitespace-nowrap">
                {submission.runtimeMs != null ? `${Math.round(submission.runtimeMs)}ms` : "—"}
              </span>
            </div>

            {statusDone && testRows.length > 0 ? (
              <div className="px-4 py-3 space-y-2">
                <div className="max-h-72 overflow-auto space-y-2 pr-1">
                {testRows.map((row) => {
                  const isExpanded = expandedTest === row.index;
                  return (
                    <div
                      key={row.index}
                      className={`rounded-lg border ${row.passed ? "border-emerald-100 dark:border-emerald-500/25 bg-emerald-50/45 dark:bg-emerald-500/10" : "border-red-100 dark:border-red-500/25 bg-red-50/45 dark:bg-red-500/10"}`}
                    >
                      <button
                        type="button"
                        onClick={() => setExpandedTest((current) => (current === row.index ? null : row.index))}
                        className="w-full flex items-center justify-between px-3 py-2.5 text-left"
                      >
                        <div className="flex items-center gap-2.5">
                          <span className={`text-sm font-bold ${row.passed ? "text-emerald-600 dark:text-emerald-400" : "text-red-600 dark:text-red-400"}`}>
                            {row.passed ? "✓" : "✗"}
                          </span>
                          <span className="text-sm font-mono text-slate-700 dark:text-slate-300">Test {row.index}</span>
                        </div>
                        <span
                          className="text-slate-400 text-xs"
                          style={{
                            transform: isExpanded ? "rotate(180deg)" : "rotate(0deg)",
                            transition: "transform 180ms ease",
                          }}
                        >
                          ▼
                        </span>
                      </button>

                      <div
                        style={{
                          maxHeight: isExpanded ? "500px" : "0px",
                          opacity: isExpanded ? 1 : 0,
                          overflow: "hidden",
                          transition: "max-height 300ms ease, opacity 180ms ease",
                        }}
                      >
                        <div className="px-3 pb-3 pt-1 space-y-2 border-t border-slate-200/70 dark:border-slate-700/70">
                          {row.input && (
                            <div>
                              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1">Input:</div>
                              <pre className="text-xs font-mono text-slate-700 dark:text-slate-300 bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-md px-2.5 py-2 overflow-auto whitespace-pre-wrap">
                                {row.input}
                              </pre>
                            </div>
                          )}
                          {row.expected !== undefined && (
                            <div>
                              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1">Expected:</div>
                              <pre className="text-xs font-mono text-slate-700 dark:text-slate-300 bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-md px-2.5 py-2 overflow-auto whitespace-pre-wrap">
                                {row.expected}
                              </pre>
                            </div>
                          )}
                          <div>
                            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1">
                              {row.got !== undefined ? "Got:" : "Details:"}
                            </div>
                            <pre className="text-xs font-mono text-slate-700 dark:text-slate-300 bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-md px-2.5 py-2 overflow-auto whitespace-pre-wrap">
                              {row.got ?? row.message ?? (row.passed ? "Passed" : "No details available")}
                            </pre>
                          </div>
                          {row.message && row.got !== undefined && (
                            <div>
                              <div className="text-[11px] font-semibold uppercase tracking-wide text-red-500 mb-1">Error:</div>
                              <pre className="text-xs font-mono text-red-700 dark:text-red-400 bg-red-50 dark:bg-red-500/10 border border-red-200 dark:border-red-500/30 rounded-md px-2.5 py-2 overflow-auto whitespace-pre-wrap">
                                {row.message}
                              </pre>
                            </div>
                          )}
                          {row.output && (
                            <div>
                              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1">
                                Output:
                              </div>
                              <pre className="text-xs font-mono text-slate-700 dark:text-slate-300 bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-md px-2.5 py-2 overflow-auto whitespace-pre-wrap">
                                {row.output}
                              </pre>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  );
                })}
                </div>
              </div>
            ) : submission.errorOutput ? (
              <div className="px-4 py-3">
                <pre className="text-xs font-mono text-red-700 dark:text-red-400 bg-red-50 dark:bg-red-500/10 border border-red-100 dark:border-red-500/25 rounded-lg p-3 overflow-auto max-h-32 whitespace-pre-wrap">
                  {submission.errorOutput}
                </pre>
              </div>
            ) : (
              <div className="px-4 py-3 text-xs font-mono text-slate-500 dark:text-slate-400">Running tests...</div>
            )}
          </div>
        )}
      </div>
      </div>

      {/* Toast Notification */}
      {toastMessage && (
        <div
          style={{
            position: 'fixed',
            bottom: '20px',
            right: '20px',
            backgroundColor: 'var(--text-primary)',
            color: 'white',
            padding: '10px 18px',
            borderRadius: '10px',
            fontSize: '13px',
            animation: 'slideUp 300ms ease forwards',
            zIndex: 1000
          }}
        >
          <style>{`
            @keyframes slideUp {
              from {
                transform: translateY(20px);
                opacity: 0;
              }
              to {
                transform: translateY(0);
                opacity: 1;
              }
            }
          `}</style>
          {toastMessage}
        </div>
      )}
    </div>
  );
}
