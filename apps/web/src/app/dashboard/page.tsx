"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Shield, Plus, Folder, Upload, LogOut, Loader2, ChevronRight, Gauge } from "lucide-react";
import api, { apiErrorMessage } from "@/lib/api";

interface Project {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
}

export default function Dashboard() {
  const router = useRouter();
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  
  // New project form
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  
  // Upload state
  const [uploadingProjectId, setUploadingProjectId] = useState<string | null>(null);

  const fetchProjects = useCallback(async () => {
    try {
      const res = await api.get("/projects");
      setProjects(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) {
      router.push("/");
      return;
    }
    // Async fetch; setState is called after the await resolves, not synchronously.
    // react-hooks/set-state-in-effect can't see through fetchProjects().
    // eslint-disable-next-line react-hooks/set-state-in-effect
    fetchProjects();
  }, [router, fetchProjects]);

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.post("/projects", { name, description });
      setProjects([res.data, ...projects]);
      setIsModalOpen(false);
      setName("");
      setDescription("");
    } catch {
      alert("Failed to create project");
    }
  };

  const handleUpload = async (projectId: string, file: File) => {
    setUploadingProjectId(projectId);
    const formData = new FormData();
    formData.append("file", file);

    try {
      await api.post(`/projects/${projectId}/scans`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setUploadingProjectId(null);
      alert("Scan queued successfully! Check your worker terminal.");
    } catch (err: unknown) {
      alert(apiErrorMessage(err, "Upload failed"));
    } finally { 
      setUploadingProjectId(null);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("token");
    router.push("/");
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-200">
      {/* Top Navigation */}
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur-md sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Shield className="h-6 w-6 text-blue-500" />
            <span className="text-lg font-bold text-white tracking-wide">CipherScope</span>
          </div>
          <div className="flex items-center gap-6">
            <Link
              href="/dashboard/benchmarks"
              className="flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors"
            >
              <Gauge className="h-4 w-4" /> Benchmarks
            </Link>
            <button
              onClick={handleLogout}
              className="flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors"
            >
              <LogOut className="h-4 w-4" /> Sign out
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-12">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-2xl font-bold text-white">Your Projects</h1>
            <p className="text-slate-400 mt-1">Manage your cryptographic inventory and scans.</p>
          </div>
          <button 
            onClick={() => setIsModalOpen(true)}
            className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 transition-colors"
          >
            <Plus className="h-4 w-4" /> New Project
          </button>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-blue-500" /></div>
        ) : projects.length === 0 ? (
          <div className="text-center py-20 bg-slate-900 border border-slate-800 rounded-xl">
            <Folder className="h-12 w-12 text-slate-600 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-white">No projects yet</h3>
            <p className="text-slate-400 mt-1 mb-6">Create a project to start scanning your codebase.</p>
            <button 
              onClick={() => setIsModalOpen(true)}
              className="bg-slate-800 hover:bg-slate-700 text-white px-4 py-2 rounded-lg text-sm font-medium inline-flex items-center gap-2 transition-colors"
            >
              <Plus className="h-4 w-4" /> Create your first project
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {projects.map((project) => (
              <div key={project.id} className="bg-slate-900 border border-slate-800 rounded-xl p-6 flex flex-col hover:border-slate-700 transition-colors group">
                <div className="flex items-start justify-between mb-4">
                  <div className="h-10 w-10 bg-blue-500/10 rounded-lg flex items-center justify-center">
                    <Folder className="h-5 w-5 text-blue-500" />
                  </div>
                  <span className="text-xs text-slate-500">{new Date(project.created_at).toLocaleDateString()}</span>
                </div>
                <h3 className="text-lg font-semibold text-white mb-1">{project.name}</h3>
                <p className="text-sm text-slate-400 mb-6 flex-1 line-clamp-2">
                  {project.description || "No description provided."}
                </p>
                
                {/* Actions */}
                <div className="mt-auto pt-4 border-t border-slate-800 space-y-2">
                  <Link 
                    href={`/dashboard/projects/${project.id}`}
                    className="flex items-center justify-between w-full py-2 px-4 bg-slate-800 hover:bg-slate-700 rounded-lg transition-colors text-sm font-medium text-white"
                  >
                    View Scans <ChevronRight className="h-4 w-4 text-slate-400" />
                  </Link>
                  <label className="flex items-center justify-center gap-2 w-full py-2 px-4 border border-slate-700 rounded-lg cursor-pointer hover:bg-slate-800 transition-colors text-sm font-medium">
                    {uploadingProjectId === project.id ? (
                      <><Loader2 className="h-4 w-4 animate-spin" /> Uploading...</>
                    ) : (
                      <><Upload className="h-4 w-4" /> Scan Source Code</>
                    )}
                    <input 
                      type="file" 
                      accept=".zip" 
                      className="hidden" 
                      disabled={uploadingProjectId !== null}
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) handleUpload(project.id, file);
                      }}
                    />
                  </label>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>

      {/* Create Project Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-xl max-w-md w-full p-6 shadow-2xl">
            <h2 className="text-xl font-bold text-white mb-4">Create New Project</h2>
            <form onSubmit={handleCreateProject} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-400 mb-1">Project Name</label>
                <input 
                  type="text" 
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-white focus:ring-2 focus:ring-blue-500 outline-none"
                  placeholder="e.g. Backend API"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-400 mb-1">Description (Optional)</label>
                <textarea 
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-white focus:ring-2 focus:ring-blue-500 outline-none resize-none h-24"
                  placeholder="Brief description of the codebase..."
                />
              </div>
              <div className="flex justify-end gap-3 pt-4">
                <button 
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="px-4 py-2 text-sm font-medium text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button 
                  type="submit"
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition-colors"
                >
                  Create Project
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
