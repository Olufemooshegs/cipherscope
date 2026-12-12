"use client";

import { useState, useEffect, Suspense } from "react";
import { useRouter, useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, Loader2, FileArchive, Clock, CheckCircle2, XCircle } from "lucide-react";
import api from "@/lib/api";

interface Scan {
  id: string;
  status: string;
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
}

function ProjectScansContent() {
  const router = useRouter();
  const params = useParams();
  const projectId = params.id as string;

  const [scans, setScans] = useState<Scan[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchScans = async () => {
      try {
        const res = await api.get(`/projects/${projectId}/scans`);
        setScans(res.data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchScans();
    
    // Auto-refresh every 3 seconds to check for pending scans
    const interval = setInterval(fetchScans, 3000);
    return () => clearInterval(interval);
  }, [projectId]);

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "pending": return <Clock className="h-5 w-5 text-yellow-500" />;
      case "running": return <Loader2 className="h-5 w-5 text-blue-500 animate-spin" />;
      case "completed": return <CheckCircle2 className="h-5 w-5 text-green-500" />;
      case "failed": return <XCircle className="h-5 w-5 text-red-500" />;
      default: return null;
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-200">
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur-md sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-6 h-16 flex items-center gap-4">
          <Link href="/dashboard" className="text-slate-400 hover:text-white transition-colors">
            <ArrowLeft className="h-5 w-5" />
          </Link>
          <span className="text-lg font-bold text-white">Project Scans</span>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-12">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-2xl font-bold text-white">Scan History</h1>
            <p className="text-slate-400 mt-1">View the status of your cryptographic scans.</p>
          </div>
        </div>

        {loading && scans.length === 0 ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-blue-500" /></div>
        ) : scans.length === 0 ? (
          <div className="text-center py-20 bg-slate-900 border border-slate-800 rounded-xl">
            <FileArchive className="h-12 w-12 text-slate-600 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-white">No scans yet</h3>
            <p className="text-slate-400 mt-1">Upload a ZIP file from the dashboard to start scanning.</p>
          </div>
        ) : (
          <div className="space-y-4">
            {scans.map((scan) => (
              <div key={scan.id} className="bg-slate-900 border border-slate-800 rounded-xl p-6 flex items-center justify-between">
                <div className="flex items-center gap-4">
                  <div className="h-12 w-12 bg-slate-950 rounded-lg flex items-center justify-center">
                    {getStatusIcon(scan.status)}
                  </div>
                  <div>
                    <h3 className="font-semibold text-white capitalize">{scan.status}</h3>
                    <p className="text-sm text-slate-500">
                      Started: {new Date(scan.created_at).toLocaleString()}
                    </p>
                    {scan.error_message && (
                      <p className="text-sm text-red-400 mt-1">{scan.error_message}</p>
                    )}
                  </div>
                </div>
                
                {scan.status === "completed" && (
                  <Link
                    href={`/dashboard/scans/${scan.id}`}
                    className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
                  >
                    View Results
                  </Link>
                )}
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}

export default function ProjectScans() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-slate-950 flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-blue-500" /></div>}>
      <ProjectScansContent />
    </Suspense>
  );
}
