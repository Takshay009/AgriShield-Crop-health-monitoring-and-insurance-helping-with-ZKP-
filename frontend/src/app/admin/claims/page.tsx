"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { getApiBase, authFetch, getErrorMessage } from "@/lib/api";
import {
  ArrowLeft,
  RefreshCw,
  ShieldCheck,
  CheckCircle2,
  XCircle,
  Clock,
  Cpu,
  ExternalLink,
  Search,
  Filter
} from "lucide-react";

interface ClaimDetail {
  id: number;
  farm_id: number;
  user_id: number;
  status: string;
  is_eligible: boolean;
  amount?: string | null;
  payout_amount?: string | null;
  proof_data?: string | null;
  tx_hash?: string | null;
  created_at: string;
  farm_name?: string | null;
  farmer_name?: string | null;
  farmer_email?: string | null;
  risk_probability?: string | null;
}

export default function AdminClaimsPage() {
  const router = useRouter();
  const [claims, setClaims] = useState<ClaimDetail[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [actionId, setActionId] = useState<number | null>(null);

  const fetchClaims = async () => {
    setLoading(true);
    const apiBase = await getApiBase();
    try {
      const meRes = await authFetch(`${apiBase}/users/me`);
      if (!meRes.ok) {
        router.push("/dashboard");
        return;
      }
      const me = await meRes.json();
      if (me.role !== "insurance_admin") {
        router.push("/dashboard");
        return;
      }

      const res = await authFetch(`${apiBase}/admin/claims/with-details`);
      if (res.ok) {
        const data = await res.json();
        setClaims(data);
      } else {
        // Fallback to basic claims list
        const basicRes = await authFetch(`${apiBase}/admin/claims`);
        if (basicRes.ok) {
          setClaims(await basicRes.json());
        }
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClaims();
  }, [router]);

  const handleDecision = async (id: number, decision: "approve" | "reject", e: React.MouseEvent) => {
    e.stopPropagation();
    setActionId(id);
    const apiBase = await getApiBase();
    try {
      const res = await authFetch(`${apiBase}/admin/claims/${id}/${decision}`, {
        method: "POST",
      });
      if (res.ok) {
        await fetchClaims();
      } else {
        const err = await res.json().catch(() => ({}));
        alert(getErrorMessage(err, `Failed to ${decision} claim`));
      }
    } catch (err) {
      console.error(err);
    } finally {
      setActionId(null);
    }
  };

  const filtered = claims.filter((c) => {
    const matchStatus = statusFilter === "all" || c.status === statusFilter;
    const q = search.toLowerCase();
    const matchSearch =
      !q ||
      c.id.toString().includes(q) ||
      (c.farm_name && c.farm_name.toLowerCase().includes(q)) ||
      (c.farmer_name && c.farmer_name.toLowerCase().includes(q));
    return matchStatus && matchSearch;
  });

  return (
    <div className="min-h-screen bg-gradient-to-b from-[#f8faf8] via-[#f2f7f3] to-[#eaf3eb] text-gray-900 pb-16 font-sans">
      {/* Header */}
      <header className="sticky top-0 z-40 bg-white/85 backdrop-blur-md border-b border-emerald-900/10 px-6 py-4 shadow-xs">
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => router.push("/admin")}
            className="text-gray-600 hover:text-gray-900 gap-1.5 rounded-xl"
          >
            <ArrowLeft className="w-4 h-4" /> Back to Admin Hub
          </Button>
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold text-emerald-800 bg-emerald-100 px-3 py-1 rounded-full border border-emerald-200">
              Insurance Underwriter Portal
            </span>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 pt-8 space-y-6">
        {/* Title Card */}
        <div className="bg-white/95 backdrop-blur rounded-3xl p-6 md:p-8 border border-emerald-900/10 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div>
            <h1 className="text-2xl md:text-3xl font-extrabold text-gray-900">
              All Claims Management Table
            </h1>
            <p className="text-xs md:text-sm text-gray-500 mt-1">
              Direct table view of all parametric filings with live ZK proof check & inline decisions.
            </p>
          </div>
          <Button
            onClick={fetchClaims}
            variant="outline"
            className="rounded-2xl border-emerald-200 text-emerald-800 hover:bg-emerald-50 gap-2 font-bold"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} /> Refresh
          </Button>
        </div>

        {/* Filters */}
        <div className="bg-white/90 backdrop-blur rounded-2xl p-4 border border-emerald-900/10 flex flex-col md:flex-row gap-3 items-center justify-between shadow-xs">
          <div className="relative w-full md:w-80">
            <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              type="text"
              placeholder="Search claim, farm, or farmer..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-10 pr-4 py-2 bg-gray-50 border border-gray-200 rounded-xl text-sm focus:outline-emerald-600"
            />
          </div>

          <div className="flex items-center gap-2 w-full md:w-auto">
            {["all", "pending", "approved", "rejected"].map((st) => (
              <button
                key={st}
                onClick={() => setStatusFilter(st)}
                className={`px-3.5 py-1.5 rounded-xl text-xs font-bold capitalize transition-all ${
                  statusFilter === st
                    ? "bg-emerald-800 text-white shadow-xs"
                    : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                }`}
              >
                {st}
              </button>
            ))}
          </div>
        </div>

        {/* Claims Table Card */}
        <Card className="bg-white/95 backdrop-blur rounded-3xl border border-emerald-900/10 shadow-sm overflow-hidden">
          <CardContent className="p-0">
            {loading ? (
              <div className="py-20 text-center flex flex-col items-center justify-center gap-3">
                <RefreshCw className="w-6 h-6 animate-spin text-emerald-700" />
                <span className="text-sm font-bold text-gray-600">Loading claims registry...</span>
              </div>
            ) : filtered.length === 0 ? (
              <div className="py-20 text-center text-gray-500 font-medium text-sm">
                No claims match current filters.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-gray-50/90 text-gray-600 uppercase font-black tracking-wider text-[10px] border-b border-gray-100">
                    <tr>
                      <th className="py-3.5 px-4">Claim ID</th>
                      <th className="py-3.5 px-4">Farm / Farmer</th>
                      <th className="py-3.5 px-4">Risk %</th>
                      <th className="py-3.5 px-4">Amount</th>
                      <th className="py-3.5 px-4">ZK Proof</th>
                      <th className="py-3.5 px-4">Tx Hash</th>
                      <th className="py-3.5 px-4">Status</th>
                      <th className="py-3.5 px-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {filtered.map((c) => {
                      const isPending = c.status === "pending";
                      const isApproved = c.status === "approved";
                      const isRejected = c.status === "rejected";
                      const riskNum = c.risk_probability ? Math.round(Number(c.risk_probability) * 100) : null;

                      return (
                        <tr
                          key={c.id}
                          onClick={() => router.push(`/admin/claims/${c.id}`)}
                          className="hover:bg-emerald-50/40 cursor-pointer transition-colors"
                        >
                          <td className="py-4 px-4 font-black text-gray-900">#{c.id}</td>
                          <td className="py-4 px-4">
                            <p className="font-bold text-gray-900">{c.farm_name || `Farm #${c.farm_id}`}</p>
                            <p className="text-[11px] text-gray-500">{c.farmer_name || `User #${c.user_id}`}</p>
                          </td>
                          <td className="py-4 px-4">
                            {riskNum !== null ? (
                              <span
                                className={`px-2 py-0.5 rounded font-black ${
                                  riskNum >= 60 ? "bg-red-100 text-red-800" : "bg-emerald-100 text-emerald-800"
                                }`}
                              >
                                {riskNum}%
                              </span>
                            ) : (
                              <span className="text-gray-400">&mdash;</span>
                            )}
                          </td>
                          <td className="py-4 px-4 font-bold text-gray-900">
                            ₹{Number(c.payout_amount || c.amount || 20000).toLocaleString("en-IN")}
                          </td>
                          <td className="py-4 px-4">
                            {c.proof_data ? (
                              <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold text-[10px]">
                                Yes (ZK)
                              </span>
                            ) : (
                              <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-800 font-bold text-[10px]">
                                Missing
                              </span>
                            )}
                          </td>
                          <td className="py-4 px-4 font-mono text-[11px] text-gray-600">
                            {c.tx_hash ? `${c.tx_hash.slice(0, 8)}...` : <span className="text-gray-400">&mdash;</span>}
                          </td>
                          <td className="py-4 px-4">
                            <span
                              className={`px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider ${
                                isApproved
                                  ? "bg-emerald-100 text-emerald-800 border border-emerald-200"
                                  : isRejected
                                  ? "bg-red-100 text-red-800 border border-red-200"
                                  : "bg-amber-100 text-amber-800 border border-amber-200"
                              }`}
                            >
                              {c.status}
                            </span>
                          </td>
                          <td className="py-4 px-4 text-right space-x-1.5" onClick={(e) => e.stopPropagation()}>
                            {isPending && (
                              <>
                                <Button
                                  size="sm"
                                  disabled={actionId === c.id || !c.is_eligible || !c.proof_data || !c.tx_hash}
                                  onClick={(e) => handleDecision(c.id, "approve", e)}
                                  className="h-7 px-2.5 text-[11px] bg-emerald-700 hover:bg-emerald-800 text-white font-bold rounded-lg"
                                >
                                  Approve
                                </Button>
                                <Button
                                  size="sm"
                                  variant="outline"
                                  disabled={actionId === c.id}
                                  onClick={(e) => handleDecision(c.id, "reject", e)}
                                  className="h-7 px-2.5 text-[11px] border-red-200 text-red-700 hover:bg-red-50 font-bold rounded-lg"
                                >
                                  Reject
                                </Button>
                              </>
                            )}
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() => router.push(`/admin/claims/${c.id}`)}
                              className="h-7 px-2 text-[11px] text-gray-600 font-bold rounded-lg"
                            >
                              Detail &rarr;
                            </Button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
