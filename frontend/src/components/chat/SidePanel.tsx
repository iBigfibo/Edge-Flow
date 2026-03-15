'use client';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  currentTicket: any;
  activeTab: 'sports' | 'markets';
  setActiveTab: (t: 'sports' | 'markets') => void;
}

const RECENT_PROMPTS = [
  'Research today\'s best picks',
  'Find over 2.5 opportunities',
  'Find mispriced markets',
  'Build low-risk ticket',
];

const PLATFORMS_SPORTS = ['Bet365', 'Pinnacle', 'DraftKings', 'FanDuel', 'Stake', '1xBet'];
const PLATFORMS_MARKETS = ['Polymarket', 'Kalshi', 'Augur', 'Gnosis'];

export default function SidePanel({ isOpen, onClose, currentTicket, activeTab, setActiveTab }: Props) {
  if (!isOpen) return null;

  return (
    <>
      {/* Backdrop */}
      <div className="fixed inset-0 bg-black/50 z-30 lg:hidden" onClick={onClose} />

      {/* Panel */}
      <aside className="fixed lg:relative inset-y-0 left-0 z-40 w-64 bg-[#161b22] border-r border-[#30363d] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-[#30363d]">
          <span className="text-[12px] font-mono text-[#8b949e] uppercase tracking-widest">Workspace</span>
          <button onClick={onClose} className="p-1 rounded text-[#4d5966] hover:text-[#8b949e] transition-colors">
            <svg width="14" height="14" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12"/>
            </svg>
          </button>
        </div>

        {/* Tabs */}
        <div className="flex border-b border-[#30363d]">
          {(['sports', 'markets'] as const).map(tab => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`flex-1 py-2 text-[11px] font-mono uppercase tracking-widest transition-colors ${
                activeTab === tab
                  ? 'text-[#00ff88] border-b-2 border-[#00ff88]'
                  : 'text-[#4d5966] hover:text-[#8b949e]'
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-5">

          {/* Platforms */}
          <section>
            <p className="text-[10px] font-mono text-[#4d5966] uppercase tracking-widest mb-2">Platforms</p>
            <div className="flex flex-wrap gap-1.5">
              {(activeTab === 'sports' ? PLATFORMS_SPORTS : PLATFORMS_MARKETS).map(p => (
                <span key={p} className="platform-badge">{p}</span>
              ))}
            </div>
          </section>

          {/* Current ticket */}
          {currentTicket && (
            <section>
              <p className="text-[10px] font-mono text-[#4d5966] uppercase tracking-widest mb-2">Current Ticket</p>
              <div className="bg-[#0d1117] border border-[#30363d] rounded-lg p-3 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="platform-badge">{currentTicket.platform}</span>
                  <span className="text-[11px] font-mono text-[#00ff88]">{currentTicket.total_odds}x</span>
                </div>
                {currentTicket.selections?.map((s: any, i: number) => (
                  <div key={i} className="border-t border-[#21262d] pt-2 first:border-0 first:pt-0">
                    <p className="text-[11px] font-mono text-[#e6edf3] leading-snug">{s.home_team} vs {s.away_team}</p>
                    <div className="flex items-center justify-between mt-0.5">
                      <span className="text-[10px] text-[#8b949e] font-mono">{s.market}</span>
                      <span className="text-[10px] text-[#00ff88] font-mono">{s.odds}</span>
                    </div>
                  </div>
                ))}
                <div className="border-t border-[#30363d] pt-2 flex justify-between items-center">
                  <span className="text-[10px] text-[#4d5966] font-mono">Potential</span>
                  <span className="text-[11px] text-[#e3b341] font-mono">
                    ${(currentTicket.stake * currentTicket.total_odds).toFixed(2)}
                  </span>
                </div>
              </div>
            </section>
          )}

          {/* Quick prompts */}
          <section>
            <p className="text-[10px] font-mono text-[#4d5966] uppercase tracking-widest mb-2">Quick Actions</p>
            <div className="space-y-1.5">
              {RECENT_PROMPTS.map(p => (
                <button key={p} className="w-full text-left text-[11px] font-mono text-[#8b949e] hover:text-[#e6edf3] bg-[#0d1117] hover:bg-[#21262d] border border-[#30363d] rounded-md px-2.5 py-1.5 transition-all">
                  {p}
                </button>
              ))}
            </div>
          </section>
        </div>

        {/* Footer */}
        <div className="border-t border-[#30363d] p-3">
          <p className="text-[10px] font-mono text-[#4d5966] text-center">EdgeFlow AI v1.0.0</p>
        </div>
      </aside>
    </>
  );
}
