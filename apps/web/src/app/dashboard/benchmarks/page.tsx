"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  Plus,
  Loader2,
  Gauge,
  Clock,
  CheckCircle2,
  XCircle,
  ChevronRight,
} from "lucide-react";
import api, { apiErrorMessage } from "@/lib/api";

interface BenchmarkRun {
  id: string;
  status: string;
  iterations: number;
  algorithms: string[] | null;
  environment: Record<string, unknown> | null;
  results: unknown[] | null;
  error_message: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

interface AlgorithmInfo {
  name: string;
  category: string;
  description: string;
  requires: string | null;
}

export default function BenchmarksPage() {
  const router = useRouter();
  const [runs, setRuns] = useState<BenchmarkRun[]>([]);
  const [algorithms, setAlgorithms] = useState<AlgorithmInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [iterations, setIterations] = useState(3);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [creating, setCreating] = useState(false);

  const fetchRuns = useCallback(async () => {
    try {
      const res = await api.get("/benchmarks/runs");
      setRuns(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchAlgorithms = useCallback(async () => {
    try {
      const res = await api.get("/benchmarks/algorithms");
      setAlgorithms(res.data);
    } catch (err) {
      console.error(err);
    }
  }, []);

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) {
      router.push("/");
      return;
    }
    // eslint-disable-next-line react-hooks/set-state-in-effect
    fetchRuns();
     
    fetchAlgorithms();
    const interval = setInterval(fetchRuns, 3000);
    return () => clearInterval(interval);
  }, [router, fetchRuns, fetchAlgorithms]);

  const openModal = () => {
    setSelected(new Set());
    setIterations(3);
    setIsModalOpen(true);
  };

  const toggleAlgo = (name: string) => {
    const next = new Set(selected);
    if (next.has(name)) next.delete(name);
    else next.add(name);
    setSelected(next);
  };

  const handleCreate = async () => {
    if (iterations < 1 || iterations > 20) {
      alert("Iterations must be between 1 and 20");
      return;
    }
    setCreating(true);
    try {
      const algoList = selected.size > 0 ? Array.from(selected) : null;
      await api.post("/benchmarks/runs", {
        iterations,
        algorithms: algoList,
      });
      setIsModalOpen(false);
      await fetchRuns();
    } catch (err: unknown) {
      alert(apiErrorMessage(err, "Failed to start benchmark"));
    } finally {
      setCreating(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "pending":
        return <Clock className="h-5 w-5 text-yellow-500" />;
      case "running":
        return <Loader2 className="h-5 w-5 text-blue-500 animate-spin" />;
      case "completed":
        return <CheckCircle2 className="h-5 w-5 text-green-500" />;
      case "failed":
        return <XCircle className="h-5 w-5 text-red-500" />;
      default:
        return null;
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-200">
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur-md sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-6 h-16 flex items-center gap-4">
          <Link
            href="/dashboard"
            className="text-slate-400 hover:text-white transition-colors"
          >
            <ArrowLeft className="h-5 w-5" />
          </Link>
          <span className="text-lg font-bold text-white">Benchmarks</span>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-12">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-2xl font-bold text-white">Benchmarks</h1>
            <p className="text-slate-400 mt-1">
              Compare classical and post-quantum cryptography performance.
            </p>
          </div>
          <button
            onClick={openModal}
            className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 transition-colors"
          >
            <Plus className="h-4 w-4" /> New run
          </button>
        </div>

        {loading && runs.length === 0 ? (
          <div className="flex justify-center py-20">
            <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
          </div>
        ) : runs.length === 0 ? (
          <div className="text-center py-20 bg-slate-900 border border-slate-800 rounded-xl">
            <Gauge className="h-12 w-12 text-slate-600 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-white">No benchmarks yet</h3>
            <p className="text-slate-400 mt-1 mb-6">
              Run your first benchmark to compare algorithms.
            </p>
            <button
              onClick={openModal}
              className="bg-slate-800 hover:bg-slate-700 text-white px-4 py-2 rounded-lg text-sm font-medium inline-flex items-center gap-2 transition-colors"
            >
              <Plus className="h-4 w-4" /> Start a benchmark
            </button>
          </div>
        ) : (
          <div className="space-y-3">
            {runs.map((run) => (
              <Link
                key={run.id}
                href={`/dashboard/benchmarks/${run.id}`}
                className="block bg-slate-900 border border-slate-800 rounded-xl p-5 hover:border-slate-700 transition-colors"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className="h-10 w-10 bg-slate-950 rounded-lg flex items-center justify-center">
                      {getStatusIcon(run.status)}
                    </div>
                    <div>
                      <h3 className="font-semibold text-white capitalize">
                        {run.status}
                      </h3>
                      <p className="text-sm text-slate-500">
                        {run.iterations} iteration(s) ·{" "}
                        {run.algorithms
                          ? `${run.algorithms.length} algorithm(s)`
                          : "all algorithms"}{" "}
                        · {new Date(run.created_at).toLocaleString()}
                      </p>
                    </div>
                  </div>
                  <ChevronRight className="h-5 w-5 text-slate-600" />
                </div>
              </Link>
            ))}
          </div>
        )}
      </main>

      {isModalOpen && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-xl max-w-lg w-full p-6 shadow-2xl max-h-[90vh] overflow-y-auto">
            <h2 className="text-xl font-bold text-white mb-4">
              New Benchmark Run
            </h2>

            <div className="space-y-5">
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">
                  Iterations per algorithm (1–20)
                </label>
                <input
                  type="number"
                  min={1}
                  max={20}
                  value={iterations}
                  onChange={(e) => setIterations(Number(e.target.value))}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-white focus:ring-2 focus:ring-blue-500 outline-none"
                />
                <p className="text-xs text-slate-500 mt-1">
                  Higher = more stable statistics, slower run. 3 is a good
                  starting point.
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">
                  Algorithms (leave unchecked for all available)
                </label>
                <div className="space-y-2 max-h-72 overflow-y-auto border border-slate-800 rounded-lg p-3 bg-slate-950">
                  {algorithms.length === 0 ? (
                    <p className="text-sm text-slate-500">
                      Loading algorithms...
                    </p>
                  ) : (
                    algorithms.map((algo) => (
                      <label
                        key={algo.name}
                        className="flex items-start gap-3 p-2 rounded hover:bg-slate-900 cursor-pointer"
                      >
                        <input
                          type="checkbox"
                          checked={selected.has(algo.name)}
                          onChange={() => toggleAlgo(algo.name)}
                          className="mt-1 accent-blue-500"
                        />
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2">
                            <span className="text-sm font-medium text-white">
                              {algo.name}
                            </span>
                            <span className="text-xs px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 capitalize">
                              {algo.category}
                            </span>
                          </div>
                          <p className="text-xs text-slate-500 mt-0.5">
                            {algo.description}
                          </p>
                        </div>
                      </label>
                    ))
                  )}
                </div>
              </div>
            </div>

            <div className="flex justify-end gap-3 pt-6">
              <button
                type="button"
                onClick={() => setIsModalOpen(false)}
                className="px-4 py-2 text-sm font-medium text-slate-400 hover:text-white"
              >
                Cancel
              </button>
              <button
                onClick={handleCreate}
                disabled={creating}
                className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition-colors disabled:opacity-50 flex items-center gap-2"
              >
                {creating && <Loader2 className="h-4 w-4 animate-spin" />}
                Start Benchmark
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}