"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  Loader2,
  Clock,
  CheckCircle2,
  XCircle,
  Cpu,
  Gauge,
} from "lucide-react";
import api from "@/lib/api";

interface LatencyStats {
  mean_ms: number;
  median_ms: number;
  p95_ms: number;
}

interface BenchmarkResult {
  algorithm: string;
  category: string;
  keygen: LatencyStats | null;
  encaps: LatencyStats | null;
  decaps: LatencyStats | null;
  sign: LatencyStats | null;
  verify: LatencyStats | null;
  public_key_bytes: number;
  private_key_bytes: number;
  signature_bytes: number;
  ciphertext_bytes: number;
  notes: string[];
}

interface BenchmarkRun {
  id: string;
  status: string;
  iterations: number;
  algorithms: string[] | null;
  environment: Record<string, unknown> | null;
  results: BenchmarkResult[] | null;
  error_message: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

function fmt(ms: number | undefined): string {
  if (ms === undefined) return "—";
  if (ms < 0.1) return ms.toFixed(3);
  if (ms < 10) return ms.toFixed(2);
  return ms.toFixed(1);
}

function BenchmarkDetailContent() {
  const params = useParams();
  const runId = params.id as string;
  const [run, setRun] = useState<BenchmarkRun | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchRun = useCallback(async () => {
    try {
      const res = await api.get(`/benchmarks/runs/${runId}`);
      setRun(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [runId]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    fetchRun();
    const interval = setInterval(fetchRun, 3000);
    return () => clearInterval(interval);
  }, [fetchRun]);

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "pending":
        return <Clock className="h-6 w-6 text-yellow-500" />;
      case "running":
        return <Loader2 className="h-6 w-6 text-blue-500 animate-spin" />;
      case "completed":
        return <CheckCircle2 className="h-6 w-6 text-green-500" />;
      case "failed":
        return <XCircle className="h-6 w-6 text-red-500" />;
      default:
        return null;
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-200">
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur-md sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-6 h-16 flex items-center gap-4">
          <Link
            href="/dashboard/benchmarks"
            className="text-slate-400 hover:text-white transition-colors"
          >
            <ArrowLeft className="h-5 w-5" />
          </Link>
          <span className="text-lg font-bold text-white">Benchmark Run</span>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-12">
        {loading && !run ? (
          <div className="flex justify-center py-20">
            <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
          </div>
        ) : !run ? (
          <div className="text-center py-20 text-slate-400">
            Benchmark run not found.
          </div>
        ) : (
          <>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 mb-6">
              <div className="flex items-center gap-4 mb-4">
                <div className="h-12 w-12 bg-slate-950 rounded-lg flex items-center justify-center">
                  {getStatusIcon(run.status)}
                </div>
                <div>
                  <h1 className="text-2xl font-bold text-white capitalize">
                    {run.status}
                  </h1>
                  <p className="text-sm text-slate-500">
                    Run ID: <code className="font-mono">{run.id}</code>
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                <div>
                  <p className="text-slate-500">Iterations</p>
                  <p className="text-white font-medium">{run.iterations}</p>
                </div>
                <div>
                  <p className="text-slate-500">Created</p>
                  <p className="text-white font-medium">
                    {new Date(run.created_at).toLocaleString()}
                  </p>
                </div>
                <div>
                  <p className="text-slate-500">Started</p>
                  <p className="text-white font-medium">
                    {run.started_at
                      ? new Date(run.started_at).toLocaleString()
                      : "—"}
                  </p>
                </div>
                <div>
                  <p className="text-slate-500">Completed</p>
                  <p className="text-white font-medium">
                    {run.completed_at
                      ? new Date(run.completed_at).toLocaleString()
                      : "—"}
                  </p>
                </div>
              </div>
            </div>

            {run.status === "failed" && run.error_message && (
              <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4 mb-6">
                <p className="text-sm text-red-400">{run.error_message}</p>
              </div>
            )}

            {(run.status === "pending" || run.status === "running") && (
              <div className="bg-blue-500/5 border border-blue-500/20 rounded-xl p-8 text-center">
                <Loader2 className="h-8 w-8 animate-spin text-blue-500 mx-auto mb-3" />
                <p className="text-slate-300">
                  Benchmark is {run.status}. Results will appear here when
                  complete.
                </p>
              </div>
            )}

            {run.status === "completed" && run.results && (
              <>
                {run.environment && (
                  <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 mb-6">
                    <h2 className="text-lg font-semibold text-white mb-3 flex items-center gap-2">
                      <Cpu className="h-5 w-5 text-blue-500" /> Environment
                    </h2>
                    <dl className="grid grid-cols-2 md:grid-cols-3 gap-4 text-sm">
                      {Object.entries(run.environment).map(([k, v]) => (
                        <div key={k}>
                          <dt className="text-slate-500">{k}</dt>
                          <dd className="text-white font-mono text-xs break-all">
                            {String(v)}
                          </dd>
                        </div>
                      ))}
                    </dl>
                  </div>
                )}

                <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
                  <div className="p-6 border-b border-slate-800">
                    <h2 className="text-lg font-semibold text-white flex items-center gap-2">
                      <Gauge className="h-5 w-5 text-blue-500" /> Results
                      (mean latency, ms)
                    </h2>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead className="bg-slate-950 text-slate-400">
                        <tr>
                          <th className="text-left px-4 py-3 font-medium">
                            Algorithm
                          </th>
                          <th className="text-left px-4 py-3 font-medium">
                            Category
                          </th>
                          <th className="text-right px-4 py-3 font-medium">
                            Keygen
                          </th>
                          <th className="text-right px-4 py-3 font-medium">
                            Encaps / Sign
                          </th>
                          <th className="text-right px-4 py-3 font-medium">
                            Decaps / Verify
                          </th>
                          <th className="text-right px-4 py-3 font-medium">
                            Public key
                          </th>
                          <th className="text-right px-4 py-3 font-medium">
                            Private key
                          </th>
                          <th className="text-right px-4 py-3 font-medium">
                            Sig / Ct
                          </th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800">
                        {run.results.map((r) => {
                          const op1 = r.encaps ?? r.sign;
                          const op2 = r.decaps ?? r.verify;
                          const artifactSize =
                            r.signature_bytes > 0
                              ? `${r.signature_bytes} B (sig)`
                              : r.ciphertext_bytes > 0
                              ? `${r.ciphertext_bytes} B (ct)`
                              : "—";
                          return (
                            <tr key={r.algorithm}>
                              <td className="px-4 py-3 text-white font-medium">
                                {r.algorithm}
                              </td>
                              <td className="px-4 py-3 text-slate-400 capitalize">
                                {r.category.replace("_", " ")}
                              </td>
                              <td className="px-4 py-3 text-right text-slate-300 font-mono">
                                {r.keygen ? fmt(r.keygen.mean_ms) : "—"}
                              </td>
                              <td className="px-4 py-3 text-right text-slate-300 font-mono">
                                {op1 ? fmt(op1.mean_ms) : "—"}
                              </td>
                              <td className="px-4 py-3 text-right text-slate-300 font-mono">
                                {op2 ? fmt(op2.mean_ms) : "—"}
                              </td>
                              <td className="px-4 py-3 text-right text-slate-300 font-mono">
                                {r.public_key_bytes
                                  ? `${r.public_key_bytes} B`
                                  : "—"}
                              </td>
                              <td className="px-4 py-3 text-right text-slate-300 font-mono">
                                {r.private_key_bytes
                                  ? `${r.private_key_bytes} B`
                                  : "—"}
                              </td>
                              <td className="px-4 py-3 text-right text-slate-300 font-mono">
                                {artifactSize}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                  <div className="p-4 text-xs text-slate-500 border-t border-slate-800">
                    All timings are mean latency in milliseconds. Sig / Ct
                    shows signature size for signature algorithms or ciphertext
                    size for key-agreement and KEM algorithms. Results are
                    specific to the environment recorded above — do not treat
                    them as universal.
                  </div>
                </div>
              </>
            )}
          </>
        )}
      </main>
    </div>
  );
}

export default function BenchmarkDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-slate-950 flex justify-center py-20">
          <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
        </div>
      }
    >
      <BenchmarkDetailContent />
    </Suspense>
  );
}