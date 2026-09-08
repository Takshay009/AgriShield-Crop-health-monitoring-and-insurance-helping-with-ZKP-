import React from "react";
import { Check, Clock, X, ShieldCheck, Cpu, Database, Award } from "lucide-react";

interface ClaimTimelineProps {
  status: string;
  hasProof: boolean;
  hasTx: boolean;
  className?: string;
}

export function ClaimTimeline({ status, hasProof, hasTx, className = "" }: ClaimTimelineProps) {
  const isApproved = status === "approved";
  const isRejected = status === "rejected";

  const steps = [
    {
      id: 1,
      name: "Created",
      desc: "Trigger & coverage recorded",
      icon: ShieldCheck,
      completed: true,
      current: false,
    },
    {
      id: 2,
      name: "ZK Proof",
      desc: "Zero-knowledge proof built",
      icon: Cpu,
      completed: hasProof || isApproved,
      current: !hasProof && status === "pending",
    },
    {
      id: 3,
      name: "On-Chain Log",
      desc: "Proof anchored to ledger",
      icon: Database,
      completed: (hasProof && hasTx) || isApproved,
      current: hasProof && !hasTx && status === "pending",
    },
    {
      id: 4,
      name: "Verification",
      desc: "ZK verifier check",
      icon: Check,
      completed: isApproved || isRejected,
      current: hasProof && hasTx && status === "pending",
    },
    {
      id: 5,
      name: isApproved ? "Paid Out" : isRejected ? "Rejected" : "Decision",
      desc: isApproved ? "Funds disbursed" : isRejected ? "Claim denied" : "Insurer underwriting",
      icon: isRejected ? X : Award,
      completed: isApproved || isRejected,
      current: false,
      failed: isRejected,
    },
  ];

  const completedCount = steps.filter((s) => s.completed).length;

  return (
    <div className={`bg-white/90 backdrop-blur-md rounded-3xl border border-emerald-900/10 p-6 shadow-sm ${className}`}>
      <div className="flex items-center justify-between mb-5">
        <div>
          <h3 className="text-sm font-extrabold text-gray-900 uppercase tracking-wider">
            Claim Lifecycle Timeline
          </h3>
          <p className="text-xs text-gray-500 mt-0.5">
            Cryptographic proof and parametric automated settlement progress
          </p>
        </div>
        <span className="text-xs font-bold text-emerald-800 bg-emerald-50 px-3 py-1 rounded-full border border-emerald-200">
          Step {completedCount} of 5 Completed
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-5 gap-3 relative">
        {steps.map((step, idx) => {
          const Icon = step.icon;
          return (
            <div
              key={step.id}
              className={`p-3.5 rounded-2xl border transition-all ${
                step.failed
                  ? "bg-red-50/80 border-red-200 text-red-900"
                  : step.completed
                  ? "bg-emerald-50/70 border-emerald-200 text-emerald-950"
                  : step.current
                  ? "bg-amber-50/80 border-amber-300 text-amber-950 ring-2 ring-amber-400/50"
                  : "bg-gray-50/60 border-gray-200 text-gray-400"
              }`}
            >
              <div className="flex items-center justify-between mb-2">
                <span
                  className={`w-7 h-7 rounded-xl flex items-center justify-center text-xs font-black ${
                    step.failed
                      ? "bg-red-600 text-white"
                      : step.completed
                      ? "bg-emerald-700 text-white"
                      : step.current
                      ? "bg-amber-500 text-white animate-pulse"
                      : "bg-gray-200 text-gray-500"
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                </span>
                <span className="text-[10px] font-bold opacity-60">0{step.id}</span>
              </div>
              <p className="text-xs font-black tracking-tight">{step.name}</p>
              <p className="text-[11px] opacity-75 mt-0.5 leading-tight">{step.desc}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
