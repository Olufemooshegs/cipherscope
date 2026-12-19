"use client";

import { useState, useEffect, Suspense } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, Loader2, ShieldAlert, ShieldCheck, ShieldX, FileCode2 } from "lucide-react";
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

interface ScanResult {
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

function ScanResultsContent() {
  const params = useParams();
  const scanId = params.id as string;

  const [results, setResults] = useState<ScanResult[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchResults = async () => {
      try {
        const res = await api.get(`/scans/${scanId}/results`);
        setResults(res.data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchResults();
  }, [scanId]);

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case "critical": return "bg-red-500/10 text-red-500 border-red-500/20";
      case "high": return "bg-orange-500/10 text-orange-500 border-orange-500/20";
      case "medium": return "bg-yellow-500/10 text-yellow-500 border-yellow-500/20";
      case "low": return "bg-blue-500/10 text-blue-500 border-blue-500/20";
      default: return "bg-slate-500/10 text-slate-400 border-slate-500/20";
    }
  };

  const getClassificationIcon = (classification: string) => {
    if (classification === "quantum_vulnerable") return <ShieldX className="h-5 w-5 text-red-500" />;
    if (classification === "classically_broken") return <ShieldAlert className="h-5 w-5 text-orange-500" />;
    if (classification === "quantum_weakened") return <ShieldAlert className="h-5 w-5 text-yellow-500" />;
    return <ShieldCheck className="h-5 w-5 text-green-500" />;
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-200">
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur-md sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-6 h-16 flex items-center gap-4">
          <Link href="/dashboard" className="text-slate-400 hover:text-white transition-colors">
            <ArrowLeft className="h-5 w-5" />
          </Link>
          <span className="text-lg font-bold text-white">Scan Findings</span>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-12">
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-white">Cryptographic Inventory</h1>
          <p className="text-slate-400 mt-1">Detected algorithms and their post-quantum risk assessments.</p>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-blue-500" /></div>
        ) : results.length === 0 ? (
          <div className="text-center py-20 bg-slate-900 border border-slate-800 rounded-xl">
            <ShieldCheck className="h-12 w-12 text-green-500 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-white">No findings detected</h3>
            <p className="text-slate-400 mt-1">This codebase is clean of the cryptographic patterns we look for.</p>
          </div>
        ) : (
          <div className="space-y-6">
            {results.map((result, idx) => (
              <div key={idx} className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
                {/* Header */}
                <div className="p-6 border-b border-slate-800 flex items-start justify-between bg-slate-900/50">
                  <div className="flex gap-4">
                    <div className="mt-1">{getClassificationIcon(result.assessment.classification)}</div>
                    <div>
                      <h3 className="text-lg font-bold text-white flex items-center gap-3">
                        {result.finding.algorithm}
                        <span className="text-xs font-mono font-normal text-slate-400 bg-slate-950 px-2 py-1 rounded-md border border-slate-800">
                          {result.finding.rule_id}
                        </span>
                      </h3>
                      <div className="flex items-center gap-2 mt-1 text-sm text-slate-400">
                        <FileCode2 className="h-4 w-4" />
                        <span>{result.finding.file_path}:{result.finding.line_number}</span>
                      </div>
                    </div>
                  </div>
                  <span className={`px-3 py-1 rounded-full text-xs font-medium border capitalize ${getPriorityColor(result.assessment.priority)}`}>
                    {result.assessment.priority} Priority
                  </span>
                </div>

                {/* Body */}
                <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-8">
                  <div>
                    <h4 className="text-sm font-semibold text-slate-300 mb-2">Evidence</h4>
                    <pre className="bg-slate-950 p-4 rounded-lg border border-slate-800 text-xs text-blue-300 overflow-x-auto">
                      <code>{result.finding.evidence}</code>
                    </pre>
                    <div className="mt-4 flex gap-4 text-xs text-slate-500">
                      <span>Family: <strong className="text-slate-300">{result.finding.algorithm_family}</strong></span>
                      <span>Operation: <strong className="text-slate-300">{result.finding.operation}</strong></span>
                      <span>Confidence: <strong className="text-slate-300 capitalize">{result.finding.confidence}</strong></span>
                    </div>
                  </div>

                  <div>
                    <h4 className="text-sm font-semibold text-slate-300 mb-2">Assessment</h4>
                    <p className="text-sm text-slate-400 leading-relaxed mb-4">
                      {result.assessment.explanation}
                    </p>
                    
                    {result.assessment.recommendations.length > 0 && (
                      <div className="bg-blue-500/5 border border-blue-500/20 rounded-lg p-4">
                        <h5 className="text-sm font-semibold text-blue-400 mb-1">Recommendation</h5>
                        <p className="text-sm text-slate-300 mb-2">{result.assessment.recommendations[0].title}</p>
                        <p className="text-xs text-slate-400">{result.assessment.recommendations[0].description}</p>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}

export default function ScanResults() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-slate-950 flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-blue-500" /></div>}>
      <ScanResultsContent />
    </Suspense>
  );
}
