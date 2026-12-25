import { useEffect, useState } from "react";

type MermaidApi = {
  initialize: (config: Record<string, unknown>) => void;
  render: (id: string, source: string) => Promise<{ svg: string }>;
};

let loader: Promise<MermaidApi> | null = null;

const loadMermaid = (): Promise<MermaidApi> => {
  if (!loader) {
    loader = import("mermaid").then((mod) => {
      const mermaid = (mod as unknown as { default: MermaidApi }).default;
      mermaid.initialize({
        startOnLoad: false,
        securityLevel: "strict",
        theme: "base",
        fontFamily: "Inter, system-ui, sans-serif",
        themeVariables: {
          primaryColor: "#ecfdf5",
          primaryBorderColor: "#34d399",
          primaryTextColor: "#0f172a",
          lineColor: "#64748b",
          secondaryColor: "#f1f5f9",
          tertiaryColor: "#ffffff",
        },
      });
      return mermaid;
    });
  }
  return loader;
};

export default function MermaidDiagram({ source, diagramId }: { source: string; diagramId: string }) {
  const [svg, setSvg] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setError(null);
    loadMermaid()
      .then((mermaid) => mermaid.render(`mmd-${diagramId}`, source))
      .then((result) => {
        if (active) setSvg(result.svg);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Could not render diagram");
      });
    return () => {
      active = false;
    };
  }, [source, diagramId]);

  if (error) {
    return (
      <div className="dg-canvas">
        <pre className="dg-ascii">{source}</pre>
      </div>
    );
  }

  return (
    <div
      className="mermaid-diagram overflow-x-auto"
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}
