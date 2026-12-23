"use client";

import React from "react";
import { Package } from "lucide-react";

const BG_BY_CATEGORY: Record<string, string> = {
  fresh: "bg-[#F4F9F1]",
  grocery: "bg-[#FEF9EE]",
  household: "bg-[#EFF6FF]",
  electronics: "bg-[#F3F4F6]",
};

export function ProductArtwork({
  sku,
  category,
}: {
  sku: string;
  category: string;
}) {
  const bg = BG_BY_CATEGORY[category] || "bg-[#F9FAFB]";
  const code = sku.toUpperCase();

  return (
    <div
      className={`w-full h-full ${bg} flex items-center justify-center relative select-none`}
    >
      {/* Subtle studio floor shadow */}
      <div className="absolute bottom-3 w-20 h-2.5 rounded-full bg-black/[0.06] blur-[2px]" />

      {code === "F-101" ? (
        /* Bananas */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <path
            d="M24 64 C32 76, 62 74, 78 44 C82 36, 77 26, 72 28 C66 44, 46 60, 26 56 C22 55, 20 60, 24 64 Z"
            fill="#FACC15"
            stroke="#CA8A04"
            strokeWidth="2.5"
          />
          <path
            d="M20 53 C28 65, 56 64, 72 34 C75 28, 71 21, 67 23 C60 38, 42 52, 24 47 C19 46, 17 50, 20 53 Z"
            fill="#FDE047"
            stroke="#CA8A04"
            strokeWidth="2.5"
          />
          <rect x="68" y="19" width="7" height="7" rx="2" fill="#78350F" />
        </svg>
      ) : code === "F-102" ? (
        /* Fresh Milk Carton */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <polygon points="33,30 50,16 67,30" fill="#E0F2FE" stroke="#0284C7" strokeWidth="2.5" strokeLinejoin="round" />
          <rect x="33" y="30" width="34" height="52" rx="3" fill="#FFFFFF" stroke="#0284C7" strokeWidth="2.5" />
          <rect x="33" y="46" width="34" height="18" fill="#0284C7" />
          <circle cx="50" cy="55" r="5" fill="#FFFFFF" />
          <rect x="44" y="14" width="12" height="4" rx="1.5" fill="#0369A1" />
        </svg>
      ) : code === "F-103" ? (
        /* Bread Loaf */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <path
            d="M22 46 C22 28, 78 28, 78 46 L76 74 C76 77, 73 79, 70 79 L30 79 C27 79, 24 77, 24 74 Z"
            fill="#FDE68A"
            stroke="#B45309"
            strokeWidth="2.5"
          />
          <path
            d="M22 46 C22 28, 78 28, 78 46 C78 50, 72 52, 68 50 L32 50 C28 52, 22 50, 22 46 Z"
            fill="#D97706"
            stroke="#B45309"
            strokeWidth="2.5"
          />
          <line x1="36" y1="57" x2="36" y2="72" stroke="#D97706" strokeWidth="2" strokeLinecap="round" />
          <line x1="50" y1="57" x2="50" y2="72" stroke="#D97706" strokeWidth="2" strokeLinecap="round" />
          <line x1="64" y1="57" x2="64" y2="72" stroke="#D97706" strokeWidth="2" strokeLinecap="round" />
        </svg>
      ) : code === "F-104" ? (
        /* Tomatoes */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <circle cx="42" cy="58" r="20" fill="#EF4444" stroke="#B91C1C" strokeWidth="2.5" />
          <circle cx="63" cy="60" r="17" fill="#DC2626" stroke="#991B1B" strokeWidth="2.5" />
          <path d="M42 38 L37 30 M42 38 L47 30 M42 38 L42 28" stroke="#15803D" strokeWidth="3" strokeLinecap="round" />
          <path d="M63 43 L59 36 M63 43 L67 36" stroke="#15803D" strokeWidth="2.5" strokeLinecap="round" />
          <circle cx="35" cy="52" r="4" fill="#FCA5A5" opacity="0.6" />
        </svg>
      ) : code === "F-105" ? (
        /* Yogurt Tub */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <polygon points="28,36 72,36 66,80 34,80" fill="#FFFFFF" stroke="#0F766E" strokeWidth="2.5" strokeLinejoin="round" />
          <rect x="25" y="28" width="50" height="9" rx="3" fill="#14B8A6" stroke="#0F766E" strokeWidth="2.5" />
          <rect x="31" y="48" width="38" height="16" rx="2" fill="#CCFBF1" />
          <circle cx="50" cy="56" r="5" fill="#0F766E" />
        </svg>
      ) : code === "F-106" ? (
        /* Eggs Carton */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <ellipse cx="36" cy="46" rx="10" ry="13" fill="#FEF3C7" stroke="#B45309" strokeWidth="2" />
          <ellipse cx="50" cy="44" rx="10" ry="13" fill="#FDE68A" stroke="#B45309" strokeWidth="2" />
          <ellipse cx="64" cy="46" rx="10" ry="13" fill="#FEF3C7" stroke="#B45309" strokeWidth="2" />
          <rect x="22" y="52" width="56" height="24" rx="5" fill="#D6D3D1" stroke="#57534E" strokeWidth="2.5" />
        </svg>
      ) : code === "G-201" ? (
        /* Basmati Rice 5kg Sack */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <path
            d="M30 28 L70 28 L76 78 C76 81, 73 83, 70 83 L30 83 C27 83, 24 81, 24 78 Z"
            fill="#FEF3C7"
            stroke="#92400E"
            strokeWidth="2.5"
          />
          <rect x="34" y="20" width="32" height="8" rx="2" fill="#F59E0B" stroke="#92400E" strokeWidth="2" />
          <circle cx="50" cy="56" r="13" fill="#14532D" />
          <text x="50" y="60" textAnchor="middle" fill="#FFFFFF" fontSize="10" fontWeight="bold">5kg</text>
        </svg>
      ) : code === "G-202" ? (
        /* Cooking Oil 5L Jug */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <rect x="30" y="34" width="40" height="48" rx="6" fill="#FBBF24" stroke="#B45309" strokeWidth="2.5" />
          <rect x="42" y="22" width="16" height="12" rx="2" fill="#D97706" stroke="#92400E" strokeWidth="2" />
          <rect x="35" y="48" width="30" height="18" rx="3" fill="#FFFFFF" stroke="#B45309" strokeWidth="1.5" />
          <circle cx="50" cy="57" r="5" fill="#F59E0B" />
        </svg>
      ) : code === "G-203" ? (
        /* Sugar 2kg Pack */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <rect x="28" y="26" width="44" height="54" rx="5" fill="#FFFFFF" stroke="#2563EB" strokeWidth="2.5" />
          <rect x="28" y="42" width="44" height="20" fill="#DBEAFE" />
          <text x="50" y="56" textAnchor="middle" fill="#1E40AF" fontSize="11" fontWeight="bold">SUGAR</text>
        </svg>
      ) : code === "G-204" ? (
        /* Tea Pack */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <rect x="28" y="26" width="44" height="54" rx="4" fill="#B91C1C" stroke="#7F1D1D" strokeWidth="2.5" />
          <rect x="34" y="38" width="32" height="22" rx="3" fill="#FEF3C7" />
          <text x="50" y="53" textAnchor="middle" fill="#7F1D1D" fontSize="11" fontWeight="bold">TEA</text>
        </svg>
      ) : code === "G-205" ? (
        /* Chana Daal */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <rect x="28" y="24" width="44" height="56" rx="8" fill="#FDE047" stroke="#A16207" strokeWidth="2.5" />
          <circle cx="50" cy="52" r="12" fill="#FFFFFF" stroke="#A16207" strokeWidth="2" />
          <circle cx="46" cy="50" r="2.5" fill="#CA8A04" />
          <circle cx="54" cy="51" r="2.5" fill="#CA8A04" />
          <circle cx="50" cy="56" r="2.5" fill="#CA8A04" />
        </svg>
      ) : code === "G-206" ? (
        /* Biscuits Family Pack */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <rect x="20" y="36" width="60" height="34" rx="6" fill="#EA580C" stroke="#9A3412" strokeWidth="2.5" />
          <circle cx="50" cy="53" r="11" fill="#FDE68A" stroke="#9A3412" strokeWidth="2" />
          <circle cx="47" cy="50" r="1.5" fill="#9A3412" />
          <circle cx="53" cy="55" r="1.5" fill="#9A3412" />
          <circle cx="52" cy="49" r="1.5" fill="#9A3412" />
        </svg>
      ) : code === "H-301" ? (
        /* Washing Powder */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <rect x="26" y="24" width="48" height="56" rx="5" fill="#2563EB" stroke="#1E3A8A" strokeWidth="2.5" />
          <circle cx="50" cy="52" r="14" fill="#FFFFFF" />
          <circle cx="46" cy="49" r="3" fill="#60A5FA" />
          <circle cx="54" cy="55" r="2.5" fill="#93C5FD" />
        </svg>
      ) : code === "H-302" ? (
        /* Dishwash Liquid */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <path d="M36 38 C36 32, 64 32, 64 38 L68 78 C68 81, 65 83, 62 83 L38 83 C35 83, 32 81, 32 78 Z" fill="#10B981" stroke="#065F46" strokeWidth="2.5" />
          <rect x="44" y="22" width="12" height="10" rx="2" fill="#FACC15" stroke="#065F46" strokeWidth="2" />
          <circle cx="50" cy="58" r="9" fill="#FFFFFF" />
        </svg>
      ) : code === "H-303" ? (
        /* Tissue Box */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <path d="M40 42 C40 24, 62 24, 60 42 Z" fill="#FFFFFF" stroke="#94A3B8" strokeWidth="2" />
          <rect x="20" y="42" width="60" height="32" rx="4" fill="#38BDF8" stroke="#0369A1" strokeWidth="2.5" />
          <ellipse cx="50" cy="45" rx="14" ry="3" fill="#0369A1" />
        </svg>
      ) : code === "E-401" ? (
        /* Electric Kettle */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <path d="M32 34 L62 34 L66 74 L28 74 Z" fill="#E2E8F0" stroke="#334155" strokeWidth="2.5" strokeLinejoin="round" />
          <path d="M62 40 C76 40, 76 66, 65 66" fill="none" stroke="#1E293B" strokeWidth="4" strokeLinecap="round" />
          <rect x="26" y="74" width="42" height="7" rx="2" fill="#1E293B" />
          <rect x="35" y="27" width="24" height="7" rx="2" fill="#475569" />
        </svg>
      ) : code === "E-402" ? (
        /* Steam Iron */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <path d="M22 68 L78 68 C78 52, 60 44, 40 44 L28 54 Z" fill="#3B82F6" stroke="#1E3A8A" strokeWidth="2.5" strokeLinejoin="round" />
          <path d="M36 44 L62 34 L68 46" fill="none" stroke="#1E293B" strokeWidth="4" strokeLinecap="round" />
          <rect x="20" y="68" width="60" height="6" rx="2" fill="#94A3B8" stroke="#334155" strokeWidth="2" />
        </svg>
      ) : code === "E-403" ? (
        /* Blender */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <polygon points="36,24 64,24 58,58 42,58" fill="#E0F2FE" stroke="#334155" strokeWidth="2.5" strokeLinejoin="round" />
          <rect x="34" y="58" width="32" height="24" rx="4" fill="#334155" />
          <circle cx="50" cy="70" r="4" fill="#94A3B8" />
          <rect x="38" y="18" width="24" height="6" rx="2" fill="#1E293B" />
        </svg>
      ) : code === "E-404" ? (
        /* LED Bulbs Pack */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <circle cx="40" cy="42" r="14" fill="#FEF08A" stroke="#CA8A04" strokeWidth="2.5" />
          <rect x="34" y="55" width="12" height="10" rx="2" fill="#94A3B8" stroke="#475569" strokeWidth="2" />
          <circle cx="62" cy="46" r="13" fill="#FEF9C3" stroke="#CA8A04" strokeWidth="2.5" />
          <rect x="56" y="58" width="12" height="10" rx="2" fill="#94A3B8" stroke="#475569" strokeWidth="2" />
        </svg>
      ) : code === "E-405" ? (
        /* Power Bank */
        <svg viewBox="0 0 100 100" className="w-24 h-24 drop-shadow-xs">
          <rect x="32" y="22" width="36" height="58" rx="6" fill="#1E293B" stroke="#0F172A" strokeWidth="2.5" />
          <circle cx="42" cy="34" r="2" fill="#22C55E" />
          <circle cx="48" cy="34" r="2" fill="#22C55E" />
          <circle cx="54" cy="34" r="2" fill="#22C55E" />
          <path d="M52 44 L45 56 L51 56 L48 68 L57 54 L51 54 Z" fill="#FACC15" />
        </svg>
      ) : (
        <Package className="w-12 h-12 text-[#6B7280]" />
      )}
    </div>
  );
}
