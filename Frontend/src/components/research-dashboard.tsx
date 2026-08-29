"use client";

import { useMemo, useState } from "react";

type Paper = {
  id: string;
  title: string;
  authors: string[];
  published: string;
  url: string;
  abstract: string;
  problem: string;
  method: string;
  results: string;
  contribution: string;
  score: number;
  cluster: number | null;
};

type Cluster = {
  id: number;
  name: string;
  size: number;
  keywords: string[];
  paper_ids: string[];
};

type LandscapeNode = {
  id: string;
  label: string;
  type: string;
  cluster: number | null;
  x: number;
  y: number;
};

type LandscapeLink = {
  source: string;
  target: string;
  value: number;
};

type ResearchResponse = {
  topic: string;
  generated_at: string;
  source: string;
  total_papers: number;
  papers: Paper[];
  clusters: Cluster[];
  landscape: {
    nodes: LandscapeNode[];
    links: LandscapeLink[];
  };
};

const defaultTopic = "RAG";
const apiBaseUrl = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000").replace(/\/$/, "");

export function ResearchDashboard() {
  const [topic, setTopic] = useState(defaultTopic);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ResearchResponse | null>(null);

  const clusterColors = useMemo(
    () => ["#60a5fa", "#34d399", "#fbbf24", "#f472b6", "#a78bfa", "#f87171"],
    [],
  );

  const runResearch = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`${apiBaseUrl}/api/research`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic, max_results: 8 }),
      });

      if (!response.ok) {
        const payload = await response.text();
        throw new Error(payload || "Research request failed");
      }

      const data = (await response.json()) as ResearchResponse;
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "An unknown error occurred");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-slate-950 text-slate-50">
      <div className="mx-auto max-w-7xl px-6 py-10">
        <header className="mb-8 flex flex-col gap-6 border-b border-slate-800 pb-8 md:flex-row md:items-end md:justify-between">
          <div>
            <p className="text-sm uppercase tracking-[0.25em] text-cyan-300">Project ID4100</p>
            <h1 className="mt-2 text-4xl font-bold tracking-tight">Secure Autonomous Research Intelligence Agent</h1>
          </div>
          <div className="flex w-full max-w-xl gap-3">
            <input
              value={topic}
              onChange={(event) => setTopic(event.target.value)}
              placeholder="Enter a research topic"
              className="flex-1 rounded-xl border border-slate-700 bg-slate-900 px-4 py-3 text-base text-white outline-none ring-0 placeholder:text-slate-400 focus:border-cyan-400"
            />
            <button
              type="button"
              onClick={runResearch}
              disabled={loading || !topic.trim()}
              className="rounded-xl bg-cyan-500 px-5 py-3 font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-300"
            >
              {loading ? "Researching..." : "Run research"}
            </button>
          </div>
        </header>

        {error ? (
          <div className="mb-8 rounded-xl border border-red-500/50 bg-red-500/10 p-4 text-red-200">
            {error}
          </div>
        ) : null}

        {result ? (
          <>
            <section className="mb-8 grid gap-4 md:grid-cols-3">
              <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
                <p className="text-sm text-slate-400">Topic</p>
                <p className="mt-2 text-xl font-semibold">{result.topic}</p>
              </div>
              <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
                <p className="text-sm text-slate-400">Papers analyzed</p>
                <p className="mt-2 text-xl font-semibold">{result.total_papers}</p>
              </div>
              <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
                <p className="text-sm text-slate-400">Source</p>
                <p className="mt-2 text-xl font-semibold">{result.source}</p>
              </div>
            </section>

            <section className="mb-8 rounded-2xl border border-slate-800 bg-slate-900 p-5">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-2xl font-semibold">Research landscape</h2>
                <span className="rounded-full border border-slate-700 px-3 py-1 text-xs uppercase tracking-[0.2em] text-slate-300">
                  {result.clusters.length} clusters
                </span>
              </div>
              <svg viewBox="0 0 700 420" className="h-[420px] w-full rounded-xl bg-slate-950">
                {result.landscape.links.map((link, index) => {
                  const source = result.landscape.nodes.find((node) => node.id === link.source);
                  const target = result.landscape.nodes.find((node) => node.id === link.target);
                  if (!source || !target) return null;
                  return (
                    <line
                      key={`${link.source}-${link.target}-${index}`}
                      x1={source.x}
                      y1={source.y}
                      x2={target.x}
                      y2={target.y}
                      stroke="rgba(94,234,212,0.45)"
                      strokeWidth={link.value}
                    />
                  );
                })}
                {result.landscape.nodes.map((node, index) => {
                  const clusterColor = clusterColors[(node.cluster ?? 0) % clusterColors.length];
                  return (
                    <g key={node.id}>
                      <circle
                        cx={node.x}
                        cy={node.y}
                        r={10 + (index % 3) * 2}
                        fill={clusterColor}
                        opacity={0.9}
                      />
                      <text x={node.x + 12} y={node.y + 4} fill="#e2e8f0" fontSize="11">
                        {node.label}
                      </text>
                    </g>
                  );
                })}
              </svg>
            </section>

            <section className="mb-8 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {result.clusters.map((cluster) => (
                <div key={cluster.id} className="rounded-2xl border border-slate-800 bg-slate-900 p-4">
                  <div className="mb-3 flex items-center justify-between">
                    <h3 className="text-lg font-semibold">{cluster.name}</h3>
                    <span className="rounded-full border border-slate-700 bg-slate-800 px-2 py-1 text-xs text-slate-200">
                      {cluster.size} papers
                    </span>
                  </div>
                  <div className="mb-3 flex flex-wrap gap-2">
                    {cluster.keywords.map((keyword) => (
                      <span key={keyword} className="rounded-full bg-cyan-500/10 px-2 py-1 text-xs text-cyan-200">
                        {keyword}
                      </span>
                    ))}
                  </div>
                  <p className="text-sm text-slate-400">Paper IDs: {cluster.paper_ids.join(", ")}</p>
                </div>
              ))}
            </section>

            <section className="space-y-6">
              {result.papers.map((paper) => (
                <article key={paper.id} className="rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-lg shadow-slate-950/30">
                  <div className="mb-4 flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
                    <div>
                      <a href={paper.url} target="_blank" rel="noreferrer" className="text-2xl font-semibold text-cyan-300 hover:text-cyan-200">
                        {paper.title}
                      </a>
                      <p className="mt-2 text-sm text-slate-400">
                        {paper.authors.join(", ")} · {paper.published}
                      </p>
                    </div>
                    <span className="rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3 py-1 text-sm font-medium text-cyan-200">
                      score {paper.score.toFixed(3)}
                    </span>
                  </div>

                  <p className="mb-5 text-sm leading-7 text-slate-300">{paper.abstract}</p>

                  <div className="grid gap-4 md:grid-cols-2">
                    <div className="rounded-xl bg-slate-950 p-4">
                      <h4 className="mb-2 text-sm font-semibold uppercase tracking-[0.2em] text-violet-300">Problem</h4>
                      <p className="text-sm text-slate-200">{paper.problem}</p>
                    </div>
                    <div className="rounded-xl bg-slate-950 p-4">
                      <h4 className="mb-2 text-sm font-semibold uppercase tracking-[0.2em] text-emerald-300">Method</h4>
                      <p className="text-sm text-slate-200">{paper.method}</p>
                    </div>
                    <div className="rounded-xl bg-slate-950 p-4">
                      <h4 className="mb-2 text-sm font-semibold uppercase tracking-[0.2em] text-amber-300">Results</h4>
                      <p className="text-sm text-slate-200">{paper.results}</p>
                    </div>
                    <div className="rounded-xl bg-slate-950 p-4">
                      <h4 className="mb-2 text-sm font-semibold uppercase tracking-[0.2em] text-pink-300">Contribution</h4>
                      <p className="text-sm text-slate-200">{paper.contribution}</p>
                    </div>
                  </div>
                </article>
              ))}
            </section>
          </>
        ) : (
          <section className="rounded-2xl border border-dashed border-slate-700 bg-slate-900 p-12 text-center text-slate-300">
            Enter a topic and run the pipeline to fetch arXiv papers, rerank them, and build the research landscape.
          </section>
        )}
      </div>
    </main>
  );
}
