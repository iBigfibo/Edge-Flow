'use client';

import { useState } from 'react';

interface Selection {
  event: string;
  home_team: string;
  away_team: string;
  market: string;
  odds: number;
  probability?: number;
  edge_pct?: number;
  risk_level?: string;
}

interface Ticket {
  id?: string;
  platform: string;
  selections: Selection[];
  total_odds: number;
  stake?: number;
  potential_return?: number;
  risk_level?: string;
  booking_code?: string;
}

interface Change {
  event: string;
  original_market: string;
  new_market: string;
  reason?: string;
}

interface Props {
  ticket?: Ticket;
  changes?: Change[];
  original?: Ticket;
}

const RISK_COLORS: Record<string, string> = {
  low:    'text-[#3fb950] bg-[#3fb950]/10 border-[#3fb950]/25',
  medium: 'text-[#e3b341] bg-[#e3b341]/10 border-[#e3b341]/25',
  high:   'text-[#f85149] bg-[#f85149]/10 border-[#f85149]/25',
};

const PLATFORM_COLORS: Record<string, string> = {
  bet365:     'text-[#00ff5f]',
  pinnacle:   'text-[#388bfd]',
  draftkings: 'text-[#e3b341]',
  fanduel:    'text-[#00bfff]',
  stake:      'text-[#a855f7]',
  '1xbet':    'text-[#f97316]',
};

export default function TicketCard({ ticket, changes, original }: Props) {
  const [showChanges, setShowChanges] = useState(false);
  const [copied, setCopied] = useState(false);

  if (!ticket) return null;

  const riskColor = RISK_COLORS[ticket.risk_level || 'medium'];
  const platformColor = PLATFORM_COLORS[ticket.platform] || 'text-[#8b949e]';

  const handleCopy = () => {
    const text = ticket.selections.map(s =>
      `${s.event} — ${s.market} @ ${s.odds}`
    ).join('\n') + `\nTotal odds: ${ticket.total_odds}x`;
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="bg-[#0d1117] border border-[#30363d] rounded-xl overflow-hidden max-w-xl">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-[#21262d] bg-[#161b22]">
        <div className="flex items-center gap-2.5">
          <div className="w-1.5 h-5 rounded-full bg-[#00ff88]" />
          <div>
            <div className="flex items-center gap-2">
              <span className="font-display font-700 text-[13px] text-[#e6edf3]">Ticket</span>
              {ticket.booking_code && (
                <span className="text-[10px] font-mono text-[#4d5966] bg-[#0d1117] border border-[#30363d] px-1.5 py-0.5 rounded">
                  #{ticket.booking_code}
                </span>
              )}
            </div>
            <span className={`text-[11px] font-mono uppercase ${platformColor}`}>{ticket.platform}</span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {/* Risk badge */}
          <span className={`text-[10px] font-mono uppercase px-2 py-0.5 rounded border ${riskColor}`}>
            {ticket.risk_level || 'medium'} risk
          </span>

          {/* Copy button */}
          <button
            onClick={handleCopy}
            className="p-1.5 rounded-md hover:bg-[#21262d] text-[#4d5966] hover:text-[#8b949e] transition-colors"
            title="Copy ticket"
          >
            {copied ? (
              <svg width="13" height="13" fill="none" viewBox="0 0 24 24" stroke="#3fb950" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            ) : (
              <svg width="13" height="13" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
              </svg>
            )}
          </button>
        </div>
      </div>

      {/* Selections */}
      <div className="divide-y divide-[#21262d]">
        {ticket.selections.map((sel, i) => (
          <div key={i} className="px-4 py-3 hover:bg-[#161b22]/50 transition-colors">
            <div className="flex items-start justify-between gap-2">
              <div className="flex-1 min-w-0">
                {/* Match */}
                <p className="text-[12px] font-mono text-[#e6edf3] leading-snug">
                  <span className="text-[#e6edf3]">{sel.home_team}</span>
                  <span className="text-[#4d5966] mx-1.5">vs</span>
                  <span className="text-[#e6edf3]">{sel.away_team}</span>
                </p>

                {/* Market */}
                <div className="flex items-center gap-2 mt-1">
                  <span className="text-[11px] font-mono text-[#8b949e]">{sel.market}</span>
                  {sel.edge_pct !== undefined && sel.edge_pct > 0 && (
                    <span className="text-[10px] font-mono text-[#3fb950] bg-[#3fb950]/10 px-1 rounded">
                      +{sel.edge_pct}% edge
                    </span>
                  )}
                </div>

                {/* Probability bar */}
                {sel.probability !== undefined && (
                  <div className="flex items-center gap-2 mt-1.5">
                    <div className="flex-1 h-1 bg-[#21262d] rounded-full overflow-hidden">
                      <div
                        className="h-full bg-[#00ff88] rounded-full transition-all duration-700"
                        style={{ width: `${(sel.probability * 100).toFixed(0)}%` }}
                      />
                    </div>
                    <span className="text-[10px] font-mono text-[#4d5966] w-8 text-right">
                      {(sel.probability * 100).toFixed(0)}%
                    </span>
                  </div>
                )}
              </div>

              {/* Odds */}
              <div className="text-right flex-shrink-0">
                <span className="font-mono font-700 text-[14px] text-[#00ff88]">{sel.odds}</span>
                <div className="mt-0.5">
                  <span className={`text-[9px] font-mono uppercase px-1 py-0.5 rounded ${
                    RISK_COLORS[sel.risk_level || 'medium']
                  }`}>
                    {sel.risk_level || 'medium'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Changes section (for risk-adjusted tickets) */}
      {changes && changes.length > 0 && (
        <div className="border-t border-[#21262d]">
          <button
            onClick={() => setShowChanges(!showChanges)}
            className="w-full flex items-center justify-between px-4 py-2.5 text-[11px] font-mono text-[#8b949e] hover:text-[#e6edf3] hover:bg-[#161b22] transition-colors"
          >
            <span className="flex items-center gap-1.5">
              <svg width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
              </svg>
              {changes.length} market{changes.length > 1 ? 's' : ''} adjusted
            </span>
            <svg
              width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="currentColor"
              className={`transition-transform ${showChanges ? 'rotate-180' : ''}`}
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
            </svg>
          </button>

          {showChanges && (
            <div className="px-4 pb-3 space-y-2">
              {changes.map((c, i) => (
                <div key={i} className="bg-[#161b22] border border-[#21262d] rounded-lg p-2.5">
                  <p className="text-[11px] font-mono text-[#8b949e] mb-1 truncate">{c.event}</p>
                  <div className="flex items-center gap-2 text-[11px] font-mono">
                    <span className="text-[#f85149] bg-[#f85149]/10 px-1.5 py-0.5 rounded line-through opacity-70">{c.original_market}</span>
                    <svg width="10" height="10" fill="none" viewBox="0 0 24 24" stroke="#4d5966">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 5l7 7m0 0l-7 7m7-7H3" />
                    </svg>
                    <span className="text-[#3fb950] bg-[#3fb950]/10 px-1.5 py-0.5 rounded">{c.new_market}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Footer totals */}
      <div className="px-4 py-3 border-t border-[#21262d] bg-[#161b22]">
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <div className="flex items-center gap-3">
              <span className="text-[11px] font-mono text-[#4d5966]">Total Odds</span>
              <span className="font-display font-800 text-[16px] text-[#00ff88]">{ticket.total_odds}x</span>
            </div>
            {ticket.stake && (
              <div className="flex items-center gap-3">
                <span className="text-[11px] font-mono text-[#4d5966]">Stake</span>
                <span className="text-[12px] font-mono text-[#8b949e]">${ticket.stake}</span>
              </div>
            )}
          </div>

          {ticket.potential_return && (
            <div className="text-right">
              <p className="text-[10px] font-mono text-[#4d5966]">Potential Return</p>
              <p className="font-display font-800 text-[18px] text-[#e3b341]">
                ${ticket.potential_return.toFixed(2)}
              </p>
            </div>
          )}
        </div>

        {/* Selections count */}
        <div className="flex items-center gap-1 mt-2 pt-2 border-t border-[#0d1117]">
          <div className="flex gap-0.5">
            {ticket.selections.map((_, i) => (
              <div
                key={i}
                className={`h-1 rounded-full ${
                  ticket.risk_level === 'low' ? 'bg-[#3fb950]' :
                  ticket.risk_level === 'high' ? 'bg-[#f85149]' : 'bg-[#e3b341]'
                }`}
                style={{ width: `${Math.max(8, 80 / ticket.selections.length)}px` }}
              />
            ))}
          </div>
          <span className="text-[10px] font-mono text-[#4d5966] ml-1">
            {ticket.selections.length} selection{ticket.selections.length !== 1 ? 's' : ''}
          </span>
        </div>
      </div>
    </div>
  );
}
