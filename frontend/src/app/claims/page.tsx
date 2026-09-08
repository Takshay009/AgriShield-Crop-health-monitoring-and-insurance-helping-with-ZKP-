"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import Link from "next/link";
import { getApiBase, authFetch, getErrorMessage } from "@/lib/api";
import { 
  ShieldCheck, 
  ArrowLeft, 
  Layers, 
  ChevronRight, 
  Calendar, 
  CheckCircle, 
  Clock, 
  XCircle,
  FileCheck,
  Plus,
  Sprout,
  Cpu,
  Languages
} from "lucide-react";
import { TRANSLATIONS, SupportedLang } from "@/lib/translations";

interface Claim {
  id: number;
  farm_id: number;
  status: string;
  is_eligible: boolean;
  amount?: string | null;
  payout_amount?: string | null;
  created_at: string;
  farm_name?: string | null;
  risk_probability?: string | null;
  proof_data?: string | null;
  tx_hash?: string | null;
}

interface Farm {
  id: number;
  name: string;
  crop_type?: string | null;
  area_hectares?: string | null;
}

export default function ClaimsPage() {
  const router = useRouter();
  const [farmFilter, setFarmFilter] = useState<string | null>(null);
  useEffect(() => { try { const q = new URLSearchParams(window.location.search); setFarmFilter(q.get("farm")); } catch { /* noop */ } }, []);
  const [claims, setClaims] = useState<Claim[]>([]);
  const [farms, setFarms] = useState<Farm[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [selectedFarmId, setSelectedFarmId] = useState<string>("");
  const [creating, setCreating] = useState(false);
  const [lang, setLang] = useState<SupportedLang>("en");

  useEffect(() => {
    const saved = localStorage.getItem("farmerpulse_lang") as SupportedLang;
    if (saved && TRANSLATIONS[saved]) setLang(saved);
  }, []);

  const handleLangChange = (newLang: SupportedLang) => {
    setLang(newLang);
    localStorage.setItem("farmerpulse_lang", newLang);
  };

  const t = TRANSLATIONS[lang] || TRANSLATIONS.en;

  const loadData = async () => {
    setLoading(true);
    const apiBase = await getApiBase();
    try {
      // 1. Fetch enriched claims
      const claimsRes = await authFetch(`${apiBase}/claims/with-details`);
      if (claimsRes.ok) {
        setClaims(await claimsRes.json());
      } else {
        const basicRes = await authFetch(`${apiBase}/claims`);
        if (basicRes.ok) setClaims(await basicRes.json());
      }

      // 2. Fetch farms for claim creation picker
      const farmsRes = await authFetch(`${apiBase}/farms`);
      if (farmsRes.ok) {
        const farmList = await farmsRes.json();
        setFarms(farmList);
        if (farmList.length > 0) setSelectedFarmId(farmList[0].id.toString());
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [router]);

  const handleCreateClaim = async () => {
    if (!selectedFarmId) return;
    setCreating(true);
    const apiBase = await getApiBase();
    try {
      const res = await authFetch(`${apiBase}/claims`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ farm_id: parseInt(selectedFarmId) }),
      });
      if (res.ok) {
        const created = await res.json();
        setShowModal(false);
        router.push(`/claims/${created.id}`);
      } else {
        const err = await res.json().catch(() => ({}));
        alert(getErrorMessage(err, "Failed to initiate claim"));
      }
    } catch (err) {
      console.error(err);
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#f0f9f4] via-[#e6f4ea] to-[#dcfce7] p-4 md:p-8 font-sans text-[#1a1c1e] relative overflow-hidden">
      {/* Decorative blurs */}
      <div className="absolute -top-40 -right-40 w-96 h-96 bg-emerald-300/30 rounded-full blur-3xl pointer-events-none"></div>
      <div className="absolute -bottom-40 -left-40 w-96 h-96 bg-[#54de99]/20 rounded-full blur-3xl pointer-events-none"></div>

      <div className="max-w-5xl mx-auto space-y-6 relative z-10 animate-in fade-in slide-in-from-bottom-4 duration-500">
        {/* Navigation */}
        <div className="flex items-center justify-between">
          <Button
            variant="outline"
            className="rounded-2xl bg-white/90 backdrop-blur-md border border-[#c0c9c0]/60 text-[#0f4d32] hover:bg-[#f0f9f4] hover:border-[#0f4d32] font-bold shadow-sm flex items-center gap-2 transition-all"
            onClick={() => router.push("/dashboard")}
          >
            <ArrowLeft className="w-4 h-4" /> Back to Dashboard
          </Button>

          <div className="flex items-center gap-3">
            {/* Language Selector */}
            <div className="flex items-center gap-1.5 bg-white/90 border border-gray-200 rounded-2xl px-3 py-1.5 text-xs font-bold text-[#00351f] shadow-xs">
              <Languages className="w-3.5 h-3.5 text-[#0f4d32]" />
              <select
                value={lang}
                onChange={(e) => handleLangChange(e.target.value as SupportedLang)}
                className="bg-transparent focus:outline-none cursor-pointer font-bold"
              >
                <option value="en">English</option>
                <option value="hi">हिंदी (Hindi)</option>
                <option value="te">తెలుగు (Telugu)</option>
                <option value="mr">मराठी (Marathi)</option>
              </select>
            </div>

            <Button
              onClick={() => setShowModal(true)}
              className="rounded-2xl bg-[#0f4d32] text-white hover:bg-[#00351f] font-bold shadow-md flex items-center gap-2"
            >
              <Plus className="w-4 h-4" /> {t.fileNewClaim}
            </Button>
          </div>
        </div>

        {/* Header Hero */}
        <div className="bg-white/85 backdrop-blur-md border border-white/60 p-6 md:p-8 rounded-3xl shadow-xl flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-[#0f4d32] to-[#00351f] text-white flex items-center justify-center shadow-lg shrink-0 transform -rotate-2 hover:rotate-0 transition-transform">
              <ShieldCheck className="w-8 h-8 text-[#54de99]" />
            </div>
            <div>
              <h1 className="text-3xl md:text-4xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-[#00351f] to-[#0f4d32]">
                {t.myClaimsTitle}
              </h1>
              <p className="text-[#556057] font-medium mt-1 flex items-center gap-2 text-sm">
                <Layers className="w-4 h-4 text-[#0f4d32]" />
                {t.tagline}
              </p>
            </div>
          </div>
        </div>

        {/* Claims List Card */}
        <Card className="bg-white/85 backdrop-blur-md border border-white/60 shadow-xl rounded-3xl overflow-hidden">
          <CardHeader className="bg-gradient-to-r from-[#f0f9f4] to-white border-b border-[#e5e7eb] p-6">
            <CardTitle className="text-lg font-extrabold text-[#1a1c1e] flex items-center gap-2">
              <FileCheck className="w-5 h-5 text-[#0f4d32]" />
              Submitted Claims ({claims.length})
            </CardTitle>
            <CardDescription className="text-xs text-[#64748b]">
              Click on any claim to view cryptographic proof and blockchain status
            </CardDescription>
          </CardHeader>

          <CardContent className="p-6">
            {loading ? (
              <div className="py-12 flex justify-center items-center gap-3">
                <div className="w-5 h-5 border-2 border-[#0f4d32] border-t-transparent rounded-full animate-spin"></div>
                <span className="font-bold text-[#0f4d32] text-sm">Loading claims...</span>
              </div>
            ) : claims.length === 0 ? (
              <div className="text-center py-16 px-4">
                <ShieldCheck className="w-12 h-12 text-[#94a3b8] mx-auto mb-3 opacity-50" />
                <p className="text-[#475569] font-bold text-base">No claims submitted yet</p>
                <p className="text-xs text-[#64748b] mt-1 max-w-sm mx-auto">
                  When a farm's climate risk score exceeds 60%, click &quot;File New Claim&quot; to begin instant parametric settlement.
                </p>
              </div>
            ) : (
              <>
              {farmFilter && (
                <div className="mb-4 flex items-center justify-between bg-emerald-50 border border-emerald-200 rounded-2xl px-4 py-2.5 text-xs font-bold text-emerald-900">
                  <span>Filtered by Farm #{farmFilter}</span>
                  <button onClick={() => router.push("/claims")} className="hover:underline">Clear filter ✕</button>
                </div>
              )}
              <div className="grid gap-4">
                {claims.filter((c) => !farmFilter || String(c.farm_id) === String(farmFilter)).map((claim) => {
                  const isApproved = claim.status === "approved";
                  const isRejected = claim.status === "rejected";
                  const riskNum = claim.risk_probability ? Math.round(Number(claim.risk_probability) * 100) : null;

                  return (
                    <Link
                      key={claim.id}
                      href={`/claims/${claim.id}`}
                      className="block p-5 rounded-2xl bg-[#f8fafc] hover:bg-white border border-[#e2e8f0] hover:border-[#54de99] hover:shadow-lg transition-all transform hover:-translate-y-0.5 group"
                    >
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                        <div className="flex items-center gap-4">
                          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#0f4d32]/10 to-[#54de99]/20 flex items-center justify-center text-[#0f4d32] font-black group-hover:scale-105 transition-transform">
                            #{claim.id}
                          </div>
                          <div>
                            <div className="flex items-center gap-2">
                              <h3 className="font-extrabold text-base text-[#1a1c1e] group-hover:text-[#0f4d32] transition-colors">
                                Parametric Claim #{claim.id}
                              </h3>
                              <span className="text-xs font-bold text-[#0f4d32] bg-emerald-50 px-2 py-0.5 rounded-lg border border-emerald-200">
                                {claim.farm_name || `Farm #${claim.farm_id}`}
                              </span>
                            </div>

                            <div className="flex flex-wrap items-center gap-3 mt-1.5 text-xs text-[#64748b]">
                              <span className="flex items-center gap-1">
                                <Calendar className="w-3.5 h-3.5" />
                                {new Date(claim.created_at).toLocaleDateString()}
                              </span>

                              {riskNum !== null && (
                                <span className={`font-black px-1.5 py-0.5 rounded text-[11px] ${riskNum >= 60 ? "bg-red-100 text-red-800" : "bg-emerald-100 text-emerald-800"}`}>
                                  Risk {riskNum}%
                                </span>
                              )}

                              <span className={claim.is_eligible ? "text-emerald-700 font-bold" : "text-red-700 font-bold"}>
                                {claim.is_eligible ? "Eligible (Risk ≥ 60%)" : "Ineligible"}
                              </span>

                              {claim.proof_data && (
                                <span className="flex items-center gap-1 text-teal-700 font-bold bg-teal-50 px-2 py-0.5 rounded border border-teal-200">
                                  <Cpu className="w-3 h-3" /> ZKP Built
                                </span>
                              )}

                              {claim.amount && (
                                <span className="font-bold text-[#0f4d32] bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
                                  {claim.status === "approved" && claim.payout_amount
                                    ? `Payout: ₹${Number(claim.payout_amount).toLocaleString("en-IN")}`
                                    : `Cover: ₹${Number(claim.amount).toLocaleString("en-IN")}`}
                                </span>
                              )}
                            </div>
                          </div>
                        </div>

                        <div className="flex items-center gap-3 self-end sm:self-center">
                          <span
                            className={`px-3.5 py-1.5 rounded-xl font-bold text-xs uppercase tracking-wider flex items-center gap-1.5 border ${
                              isApproved
                                ? "bg-emerald-100 text-emerald-800 border-emerald-300"
                                : isRejected
                                ? "bg-red-100 text-red-800 border-red-300"
                                : "bg-amber-100 text-amber-800 border-amber-300"
                            }`}
                          >
                            {isApproved ? (
                              <CheckCircle className="w-3.5 h-3.5 text-emerald-600" />
                            ) : isRejected ? (
                              <XCircle className="w-3.5 h-3.5 text-red-600" />
                            ) : (
                              <Clock className="w-3.5 h-3.5 text-amber-600" />
                            )}
                            {claim.status}
                          </span>
                          <ChevronRight className="w-5 h-5 text-[#94a3b8] group-hover:text-[#0f4d32] group-hover:translate-x-1 transition-transform" />
                        </div>
                      </div>
                    </Link>
                  );
                })}
              </div>
              </>
            )}
          </CardContent>
        </Card>
      </div>

      {/* New Claim Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl max-w-md w-full p-6 shadow-2xl border border-gray-100 space-y-4 animate-in fade-in zoom-in-95 duration-200">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-extrabold text-[#00351f] flex items-center gap-2">
                <Sprout className="w-5 h-5 text-[#0f4d32]" /> File Parametric Claim
              </h3>
              <button
                onClick={() => setShowModal(false)}
                className="text-gray-400 hover:text-gray-600 font-bold"
              >
                &times;
              </button>
            </div>

            <p className="text-xs text-gray-500">
              Select an insured farm to trigger an automated claim evaluation against its latest satellite risk index.
            </p>

            {farms.length === 0 ? (
              <p className="text-xs text-amber-700 bg-amber-50 p-3 rounded-xl">
                No farms registered yet. Add a farm first from the Dashboard.
              </p>
            ) : (
              <div className="space-y-2">
                <label className="text-xs font-bold text-gray-700 uppercase tracking-wider">
                  Select Farm
                </label>
                <select
                  value={selectedFarmId}
                  onChange={(e) => setSelectedFarmId(e.target.value)}
                  className="w-full p-3 border border-gray-300 rounded-xl text-sm font-semibold bg-gray-50 focus:outline-[#0f4d32]"
                >
                  {farms.map((f) => (
                    <option key={f.id} value={f.id}>
                      #{f.id} &mdash; {f.name} ({f.crop_type || "Crop"} &bull; {f.area_hectares || "1.0"} ha)
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="flex items-center justify-end gap-2 pt-2">
              <Button
                variant="outline"
                onClick={() => setShowModal(false)}
                className="rounded-xl text-xs font-bold"
              >
                Cancel
              </Button>
              <Button
                disabled={creating || farms.length === 0}
                onClick={handleCreateClaim}
                className="rounded-xl bg-[#0f4d32] text-white hover:bg-[#00351f] text-xs font-bold"
              >
                {creating ? "Submitting..." : "Submit Claim"}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
