'use client';

const SUGGESTIONS = [
  { label: "⚡ Today's best tips", prompt: "Give me today's best betting tips" },
  { label: '📊 Research today\'s picks', prompt: 'Research today\'s Premier League fixtures and give me statistically backed picks' },
  { label: '💰 Find arb opportunities', prompt: 'Find arbitrage opportunities in today\'s football matches' },
  { label: '📈 Find mispriced markets', prompt: 'Find prediction markets today where the probability seems mispriced' },
  { label: '🎟️ Build a low-risk ticket', prompt: 'Build a low-risk accumulator ticket for today\'s games on Bet365' },
  { label: '🔀 Scan market arb', prompt: 'Scan for arbitrage between Polymarket and Kalshi prediction markets' },
];

interface Props {
  onSelect: (prompt: string) => void;
}

export default function SuggestionChips({ onSelect }: Props) {
  return (
    <div className="w-full max-w-lg">
      <p className="text-[11px] text-[#4d5966] font-mono mb-3 text-center uppercase tracking-widest">Try these</p>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {SUGGESTIONS.map((s) => (
          <button
            key={s.prompt}
            onClick={() => onSelect(s.prompt)}
            className="text-left text-[12px] font-mono text-[#8b949e] hover:text-[#e6edf3] bg-[#161b22] hover:bg-[#21262d] border border-[#30363d] hover:border-[#444c56] rounded-lg px-3 py-2.5 transition-all leading-snug"
          >
            {s.label}
          </button>
        ))}
      </div>
    </div>
  );
}
