"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  Loader2,
  Download,
  FileText,
  ShieldAlert,
  ShieldCheck,
  ShieldX,
  FileCode2,
  Info,
} from "lucide-react";
import api from "@/lib/api";

interface Recommendation {
  title: string;
  description: string;
  recommended_algorithm: string | null;
  recommended_operation: string;
  priority: string;
  references: string[];
  engineering_considerations: string[];
}

interface ReportFinding {
  finding: {
    rule_id: string;
    algorithm: string;
    algorithm_family: string;
    operation: string;
    file_path: string;
    line_number: number;
    language: string;
    confidence: string;
    evidence: string;
  };
  assessment: {
    classification: string;
    priority: string;
    confidence: string;
    explanation: string;
    limitations: string[];
    recommendations: Recommendation[];
  };
}

interface ReportPayload {
  schema_version: string;
  report_type: string;
  generated_at: string;
  generated_by: string | null;
  project: { id: string; name: string; description: string | null };
  scan: {
    id: string;
    status: string;
    scanner_version: string | null;
    assessor_version: string | null;
    created_at: string | null;
    completed_at: string | null;
    summary: { total_findings: number };
  };
  findings: ReportFinding[];
  methodology: {
    scanner: string;
    assessor: string;
    notes: string[];
    limitations: string[];
  };
}

interface Report {
  id: string;
  project_id: string;
  scan_id: string;
  report_type: string;
  payload: ReportPayload;
  created_at: string;
  created_by: string | null;
}

function getPriorityColor(priority: string) {
  switch (priority) {
    case "critical":
      return "bg-red-500/10 text-red-500 border-red-500/20";
    case "high":
      return "bg-orange-500/10 text-orange-500 border-orange-500/20";
    case "medium":
      return "bg-yellow-500/10 text-yellow-500 border-yellow-500/20";
    case "low":
      return "bg-blue-500/10 text-blue-500 border-blue-500/20";
    default:
      return "bg-slate-500/10 text-slate-400 border-slate-500/20";
  }
}

function getClassificationIcon(classification: string) {
  if (classification === "quantum_vulnerable")
    return <ShieldX className="h-5 w-5 text-red-500" />;
  if (classification === "classically_broken")
    return <ShieldAlert className="h-5 w-5 text-orange-500" />;
  if (classification === "quantum_weakened")
    return <ShieldAlert className="h-5 w-5 text-yellow-500" />;
  return <ShieldCheck className="h-5 w-5 text-green-500" />;
}

function ReportDetailContent() {
  const params = useParams();
  const reportId = params.id as string;
  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);

  const fetchReport = useCallback(async () => {
    try {
      const res = await api.get(`/reports/${reportId}`);
      setReport(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [reportId]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    fetchReport();
  }, [fetchReport]);

  const handleDownloadPDF = async () => {
    setDownloading(true);
    try {
      const res = await api.get(`/reports/${reportId}/pdf`, {
        responseType: "blob",
      });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `cipherscope-report-${reportId}.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error(err);
      alert("Failed to download PDF");
    } finally {
      setDownloading(false);
    }
  };

  if (loading && !report) {
    return (
      <div className="min-h-screen bg-slate-950 flex justify-center py-20">
        <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
      </div>
    );
  }

  if (!report) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-200">
        <div className="max-w-5xl mx-auto px-6 py-20 text-center">
          <p className="text-slate-400">Report not found.</p>
          <Link
            href="/dashboard"
            className="text-blue-400 hover:text-blue-300 text-sm mt-4 inline-block"
          >
            Back to dashboard
          </Link>
        </div>
      </div>
    );
  }

  const { payload } = report;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-200">
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur-md sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link
              href={`/dashboard/projects/${payload.project.id}`}
              className="text-slate-400 hover:text-white transition-colors"
            >
              <ArrowLeft className="h-5 w-5" />
            </Link>
            <span className="text-lg font-bold text-white">Report</span>
          </div>
          <button
            onClick={handleDownloadPDF}
            disabled={downloading}
            className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors disabled:opacity-50"
          >
            {downloading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Download className="h-4 w-4" />
            )}
            Download PDF
          </button>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-12 space-y-6">
        {/* Summary card */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
          <div className="flex items-start justify-between mb-6">
            <div>
              <h1 className="text-2xl font-bold text-white">
                Cryptographic Report
              </h1>
              <p className="text-slate-400 mt-1">
                {payload.project.name}
              </p>
            </div>
            <div className="text-right text-xs text-slate-500">
              <p>
                Schema <code className="font-mono">v{payload.schema_version}</code>
              </p>
              <p>
                Generated{" "}
                {new Date(payload.generated_at).toLocaleString()}
              </p>
            </div>
          </div>

          <dl className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <div>
              <dt className="text-slate-500">Project</dt>
              <dd className="text-white font-medium truncate">
                {payload.project.name}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Scan</dt>
              <dd className="text-white font-mono text-xs">
                {payload.scan.id.slice(0, 8)}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Scanner</dt>
              <dd className="text-white font-mono text-xs">
                {payload.methodology.scanner}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Assessor</dt>
              <dd className="text-white font-mono text-xs">
                {payload.methodology.assessor}
              </dd>
            </div>
          </dl>

          <div className="mt-4 pt-4 border-t border-slate-800">
            <p className="text-sm text-slate-400">
              <strong className="text-white">
                {payload.findings.length}
              </strong>{" "}
              finding{payload.findings.length === 1 ? "" : "s"} recorded
              {payload.generated_by && (
                <>
                  {" "}
                  · generated by{" "}
                  <span className="text-white">{payload.generated_by}</span>
                </>
              )}
            </p>
          </div>
        </div>

        {/* Findings */}
        <div className="space-y-4">
          <h2 className="text-xl font-bold text-white px-1">Findings</h2>

          {payload.findings.length === 0 ? (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-12 text-center">
              <ShieldCheck className="h-12 w-12 text-green-500 mx-auto mb-3" />
              <p className="text-slate-400">
                No findings were recorded for this scan.
              </p>
            </div>
          ) : (
            payload.findings.map((item, idx) => (
              <div
                key={`${item.finding.rule_id}-${idx}`}
                className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden"
              >
                <div className="p-6 border-b border-slate-800 flex items-start justify-between bg-slate-900/50">
                  <div className="flex gap-4">
                    <div className="mt-1">
                      {getClassificationIcon(item.assessment.classification)}
                    </div>
                    <div>
                      <h3 className="text-lg font-bold text-white flex items-center gap-3">
                        {item.finding.algorithm}
                        <span className="text-xs font-mono font-normal text-slate-400 bg-slate-950 px-2 py-1 rounded-md border border-slate-800">
                          {item.finding.rule_id}
                        </span>
                      </h3>
                      <div className="flex items-center gap-2 mt-1 text-sm text-slate-400">
                        <FileCode2 className="h-4 w-4" />
                        <span>
                          {item.finding.file_path}:{item.finding.line_number}
                        </span>
                      </div>
                    </div>
                  </div>
                  <span
                    className={`px-3 py-1 rounded-full text-xs font-medium border capitalize ${getPriorityColor(
                      item.assessment.priority
                    )}`}
                  >
                    {item.assessment.priority} Priority
                  </span>
                </div>

                <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-8">
                  <div>
                    <h4 className="text-sm font-semibold text-slate-300 mb-2">
                      Evidence
                    </h4>
                    <pre className="bg-slate-950 p-4 rounded-lg border border-slate-800 text-xs text-blue-300 overflow-x-auto">
                      <code>{item.finding.evidence}</code>
                    </pre>
                    <div className="mt-4 flex flex-wrap gap-4 text-xs text-slate-500">
                      <span>
                        Family:{" "}
                        <strong className="text-slate-300">
                          {item.finding.algorithm_family}
                        </strong>
                      </span>
                      <span>
                        Operation:{" "}
                        <strong className="text-slate-300">
                          {item.finding.operation}
                        </strong>
                      </span>
                      <span>
                        Confidence:{" "}
                        <strong className="text-slate-300 capitalize">
                          {item.finding.confidence}
                        </strong>
                      </span>
                    </div>
                  </div>

                  <div>
                    <h4 className="text-sm font-semibold text-slate-300 mb-2">
                      Assessment
                    </h4>
                    <p className="text-sm text-slate-400 leading-relaxed mb-4">
                      {item.assessment.explanation}
                    </p>

                    {item.assessment.limitations.length > 0 && (
                      <div className="bg-yellow-500/5 border border-yellow-500/20 rounded-lg p-3 mb-4">
                        <p className="text-xs font-semibold text-yellow-500 mb-1">
                          Limitations
                        </p>
                        <ul className="text-xs text-slate-400 space-y-0.5">
                          {item.assessment.limitations.map((l, i) => (
                            <li key={i} className="font-mono">
                              {l}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {item.assessment.recommendations.length > 0 && (
                      <div className="bg-blue-500/5 border border-blue-500/20 rounded-lg p-4">
                        <h5 className="text-sm font-semibold text-blue-400 mb-1">
                          Recommendation
                        </h5>
                        <p className="text-sm text-slate-300 mb-2">
                          {item.assessment.recommendations[0].title}
                        </p>
                        <p className="text-xs text-slate-400">
                          {item.assessment.recommendations[0].description}
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Methodology */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
          <h2 className="text-xl font-bold text-white flex items-center gap-2 mb-4">
            <Info className="h-5 w-5 text-blue-500" />
            Methodology & Limitations
          </h2>

          <div className="space-y-5">
            <div>
              <h3 className="text-sm font-semibold text-slate-300 mb-2">
                Notes
              </h3>
              <ul className="space-y-1.5 text-sm text-slate-400">
                {payload.methodology.notes.map((n, i) => (
                  <li key={i} className="flex gap-2">
                    <span className="text-slate-600">•</span>
                    <span>{n}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div>
              <h3 className="text-sm font-semibold text-slate-300 mb-2">
                Limitations
              </h3>
              <ul className="space-y-1.5 text-sm text-slate-400">
                {payload.methodology.limitations.map((l, i) => (
                  <li key={i} className="flex gap-2">
                    <span className="text-slate-600">•</span>
                    <span>{l}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>

        {/* Meta */}
        <div className="text-center text-xs text-slate-600 pb-6">
          <p className="flex items-center justify-center gap-2">
            <FileText className="h-3 w-3" />
            Report {report.id}
          </p>
        </div>
      </main>
    </div>
  );
}

export default function ReportDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-slate-950 flex justify-center py-20">
          <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
        </div>
      }
    >
      <ReportDetailContent />
    </Suspense>
  );
}