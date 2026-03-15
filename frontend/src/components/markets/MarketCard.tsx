'use client';

import { useState } from 'react';

interface MarketOpportunity {
  id: string;
  platform: string;
  title: string;
  market_yes_probability: number;
  ai_yes_probability: number;
  edge: number;
  confidence: number;
  reasoning?: string;
  volume?: number;
  liquidity?: number;
  url?: string;
}

interface Props {
  data: {
    total_markets_analyzed: number;
    opportunities_found: number;
    min_edge_threshold: number;
    opportunities: MarketOpportunity[];
  };
}

const PLATFORM_COLORS: Record<string, { text: string; bg: string; border: string }> = {
  polymarket: { text: 'text-[#6366f1]', bg: 'bg-[#6366f1]/10', border: 'border-[#6366f1]/25' },
  kalshi:     { text: 'text-[#06b6d4]', bg: 'bg-[#06b6d4]/10', border: 'border-[#06b6d4]/25' },
  augur:      { text: 'text-[#f59e0b]', bg: 'bg-[#f59e0b]/10', border: 'border-[#f59e0b]/25' },
  gnosis:     { text: 'text-[#10b981]', bg: 'bg-[#10b981]/10', border: 'border-[#10b981]/25' },
};

function formatVolume(v?: number): string {
  if (!v) return 'N/A';
  if (v >= 1_000_000) return `$${(v / 1_000_000).toFixed(1)}M`;
  if (v >= 1_000) return `$${(v / 1_000).toFixed(0)}K`;
  return `$${v}`;
}

export default function MarketCard({ data }: Props) {
  const [expanded, setExpanded] = useState<string | null>(data.opportunities[0]?.id || null);

  if (!data?.opportunities?.length) return null;

  return (
    <div className="bg-[#0d1117] border border-[#30363d] rounded-xl overflow-hidden max-w-xl">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-[#21262d] bg-[#161b22]">
        <div className="flex items-center gap-2.5">
          <div className="w-1.5 h-5 rounded-full bg-[#a855f7]" />
          <div>
            <span className="font-display font-700 text-[13px] text-[#e6edf3]">Market Opportunities</span>
            <p className="text-[11px] font-mono text-[#4d5966]">
              Min edge ≥ {(data.min_edge_threshold * 100).toFixed(0)}%
            </p>
          </div>
        </div>
        <div className="text-right">
          <p className="text-[10px] font-mono text-[#4d5966]">Analyzed</p>
          <p className="text-[12px] font-mono text-[#8b949e]">{data.total_markets_analyzed} markets</p>
        </div>
      </div>

      {/* Opportunities */}
      <div className="divide-y divide-[#21262d]">
        {data.opportunities.map((opp) => {
          const isOpen = expanded === opp.id;
          const side = opp.edge > 0 ? 'YES' : 'NO';
          const sideProb = side === 'YES' ? opp.ai_yes_probability : 1 - opp.ai_yes_probability;
          const mktProb = side === 'YES' ? opp.market_yes_probability : 1 - opp.market_yes_probability;
          const platformStyle = PLATFORM_COLORS[opp.platform] || PLATFORM_COLORS.polymarket;
          const edgePct = Math.abs(opp.edge) * 100;

          return (
            <div key={opp.id}>
              <button
                onClick={() => setExpanded(isOpen ? null : opp.id)}
                className="w-full px-4 py-3 hover:bg-[#161b22]/60 transition-colors text-left"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    {/* Platform + Side */}
                    <div className="flex items-center gap-2 mb-1">
                      <span className={`text-[10px] font-mono uppercase px-1.5 py-0.5 rounded border ${platformStyle.text} ${platformStyle.bg} ${platformStyle.border}`}>
                        {opp.platform}
                      </span>
                      <span className={`text-[10px] font-mono font-700 px-1.5 py-0.5 rounded ${
                        side === 'YES'
                          ? 'text-[#3fb950] bg-[#3fb950]/10'
                          : 'text-[#f85149] bg-[#f85149]/10'
                      }`}>
                        {side}
                      </span>
                    </div>

                    {/* Title */}
                    <p className="text-[12px] font-mono text-[#e6edf3] leading-snug line-clamp-2">{opp.title}</p>
                  </div>

                  {/* Edge badge */}
                  <div className="flex-shrink-0 text-right">
                    <div className="bg-[#00ff88]/10 border border-[#00ff88]/20 rounded-lg px-2 py-1.5">
                      <p className="text-[10px] font-mono text-[#4d5966]">Edge</p>
                      <p className="font-display font-800 text-[14px] text-[#00ff88]">+{edgePct.toFixed(1)}%</p>
                    </div>
                  </div>
                </div>

                {/* Probability comparison bar */}
                <div className="mt-2.5 flex items-center gap-2">
                  <div className="flex-1 relative h-4 bg-[#21262d] rounded-full overflow-hidden">
                    {/* Market probability */}
                    <div
                      className="absolute inset-y-0 left-0 bg-[#4d5966] rounded-full transition-all duration-700"
                      style={{ width: `${(mktProb * 100).toFixed(0)}%` }}
                    />
                    {/* AI probability */}
                    <div
                      className="absolute inset-y-0 left-0 bg-[#00ff88]/40 border-r-2 border-[#00ff88] rounded-full transition-all duration-700"
                      style={{ width: `${(sideProb * 100).toFixed(0)}%` }}
                    />
                    {/* Labels */}
                    <div className="absolute inset-0 flex items-center justify-between px-1.5">
                      <span className="text-[9px] font-mono text-[#8b949e]">Mkt {(mktProb * 100).toFixed(0)}%</span>
                      <span className="text-[9px] font-mono text-[#00ff88]">AI {(sideProb * 100).toFixed(0)}%</span>
                    </div>
                  </div>

                  <svg
                    width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="#4d5966"
                    className={`flex-shrink-0 transition-transform ${isOpen ? 'rotate-180' : ''}`}
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </div>
              </button>

              {/* Expanded */}
              {isOpen && (
                <div className="px-4 pb-4 bg-[#0a0e13] border-t border-[#21262d]">
                  <div className="pt-3 space-y-3">

                    {/* Probability detail */}
                    <div className="grid grid-cols-3 gap-2">
                      {[
                        { label: 'Market', value: `${(mktProb * 100).toFixed(0)}%`, color: 'text-[#8b949e]' },
                        { label: 'AI Model', value: `${(sideProb * 100).toFixed(0)}%`, color: 'text-[#00ff88]' },
                        { label: 'Edge', value: `+${edgePct.toFixed(1)}%`, color: 'text-[#3fb950]' },
                      ].map(({ label, value, color }) => (
                        <div key={label} className="bg-[#161b22] border border-[#21262d] rounded-lg p-2 text-center">
                          <p className="text-[10px] font-mono text-[#4d5966] mb-0.5">{label}</p>
                          <p className={`font-display font-800 text-[15px] ${color}`}>{value}</p>
                        </div>
                      ))}
                    </div>

                    {/* Stats row */}
                    <div className="flex gap-3">
                      <div className="flex-1 bg-[#161b22] border border-[#21262d] rounded-lg p-2">
                        <p className="text-[10px] font-mono text-[#4d5966]">Volume</p>
                        <p className="text-[12px] font-mono text-[#8b949e] mt-0.5">{formatVolume(opp.volume)}</p>
                      </div>
                      <div className="flex-1 bg-[#161b22] border border-[#21262d] rounded-lg p-2">
                        <p className="text-[10px] font-mono text-[#4d5966]">Liquidity</p>
                        <p className="text-[12px] font-mono text-[#8b949e] mt-0.5">{formatVolume(opp.liquidity)}</p>
                      </div>
                      <div className="flex-1 bg-[#161b22] border border-[#21262d] rounded-lg p-2">
                        <p className="text-[10px] font-mono text-[#4d5966]">Confidence</p>
                        <p className="text-[12px] font-mono text-[#e3b341] mt-0.5">{(opp.confidence * 100).toFixed(0)}%</p>
                      </div>
                    </div>

                    {/* AI reasoning */}
                    {opp.reasoning && (
                      <div className="bg-[#00ff88]/5 border border-[#00ff88]/15 rounded-lg p-3">
                        <p className="text-[10px] font-mono text-[#00ff88] uppercase tracking-widest mb-1.5">AI Reasoning</p>
                        <p className="text-[11px] font-mono text-[#8b949e] leading-relaxed">{opp.reasoning}</p>
                      </div>
                    )}

                    {/* Link */}
                    {opp.url && (
                      <a
                        href={opp.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-1.5 text-[11px] font-mono text-[#388bfd] hover:text-[#58a6ff] transition-colors"
                      >
                        View on {opp.platform}
                        <svg width="10" height="10" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                        </svg>
                      </a>
                    )}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Footer */}
      <div className="px-4 py-2.5 border-t border-[#21262d] bg-[#161b22] flex items-center justify-between">
        <span className="text-[10px] font-mono text-[#4d5966]">
          {data.opportunities_found} opportunities found
        </span>
        <span className="text-[10px] font-mono text-[#4d5966]">
          Avg edge: {data.opportunities.length > 0
            ? (data.opportunities.reduce((s, o) => s + Math.abs(o.edge), 0) / data.opportunities.length * 100).toFixed(1)
            : 0}%
        </span>
      </div>
    </div>
  );
}
