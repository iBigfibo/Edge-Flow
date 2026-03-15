'use client';

import { useState } from 'react';

interface FixtureResult {
  fixture: {
    id: string;
    home_team: string;
    away_team: string;
    competition: string;
    kickoff: string;
  };
  probabilities: {
    home_win: number;
    draw: number;
    away_win: number;
    over_2_5: number;
    btts: number;
  };
  expected_goals: {
    home: number;
    away: number;
    total: number;
  };
  edge?: Record<string, number>;
  team_form?: { home: string; away: string };
  recommendation?: string;
  confidence: number;
}

interface ResearchData {
  date: string;
  competition: string;
  fixtures_analyzed: number;
  results: FixtureResult[];
}

interface Props {
  data: ResearchData;
}

function FormBadge({ form }: { form: string }) {
  return (
    <div className="flex gap-0.5">
      {form.slice(-5).split('').map((char, i) => (
        <span
          key={i}
          className={`w-4 h-4 rounded-sm text-[9px] font-mono font-700 flex items-center justify-center ${
            char === 'W' ? 'bg-[#3fb950]/20 text-[#3fb950]' :
            char === 'D' ? 'bg-[#e3b341]/20 text-[#e3b341]' :
            'bg-[#f85149]/20 text-[#f85149]'
          }`}
        >
          {char}
        </span>
      ))}
    </div>
  );
}

function ProbBar({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-[10px] font-mono text-[#4d5966] w-6 flex-shrink-0">{label}</span>
      <div className="flex-1 h-1.5 bg-[#21262d] rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-700"
          style={{ width: `${(value * 100).toFixed(0)}%`, background: color }}
        />
      </div>
      <span className="text-[10px] font-mono text-[#8b949e] w-8 text-right">{(value * 100).toFixed(0)}%</span>
    </div>
  );
}

export default function ResearchCard({ data }: Props) {
  const [expanded, setExpanded] = useState<string | null>(data.results[0]?.fixture.id || null);

  if (!data?.results?.length) return null;

  return (
    <div className="bg-[#0d1117] border border-[#30363d] rounded-xl overflow-hidden max-w-xl">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-[#21262d] bg-[#161b22]">
        <div className="flex items-center gap-2.5">
          <div className="w-1.5 h-5 rounded-full bg-[#388bfd]" />
          <div>
            <span className="font-display font-700 text-[13px] text-[#e6edf3]">Research Results</span>
            <p className="text-[11px] font-mono text-[#4d5966]">{data.competition} · {data.date}</p>
          </div>
        </div>
        <span className="text-[11px] font-mono text-[#8b949e] bg-[#21262d] border border-[#30363d] px-2 py-0.5 rounded">
          {data.fixtures_analyzed} fixtures
        </span>
      </div>

      {/* Fixture list */}
      <div className="divide-y divide-[#21262d]">
        {data.results.map((result) => {
          const isOpen = expanded === result.fixture.id;
          const { fixture, probabilities, edge, team_form, recommendation, confidence } = result;

          // Find best edge pick
          const bestEdge = edge ? Object.entries(edge).sort((a, b) => b[1] - a[1])[0] : null;
          const hasEdge = bestEdge && bestEdge[1] > 0.05;

          return (
            <div key={fixture.id}>
              {/* Fixture row */}
              <button
                onClick={() => setExpanded(isOpen ? null : fixture.id)}
                className="w-full px-4 py-3 hover:bg-[#161b22]/60 transition-colors text-left"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    {/* Teams */}
                    <div className="flex items-center gap-2">
                      <p className="text-[12px] font-mono text-[#e6edf3] leading-snug">
                        {fixture.home_team}
                        <span className="text-[#4d5966] mx-1.5">vs</span>
                        {fixture.away_team}
                      </p>
                      {hasEdge && (
                        <span className="text-[9px] font-mono text-[#00ff88] bg-[#00ff88]/10 px-1.5 py-0.5 rounded flex-shrink-0">
                          EDGE
                        </span>
                      )}
                    </div>

                    {/* Competition + kickoff */}
                    <p className="text-[10px] font-mono text-[#4d5966] mt-0.5">
                      {fixture.competition}
                      {fixture.kickoff && (
                        <span className="ml-2">
                          {new Date(fixture.kickoff).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </span>
                      )}
                    </p>

                    {/* Recommendation */}
                    {recommendation && (
                      <p className="text-[11px] font-mono text-[#3fb950] mt-1">→ {recommendation}</p>
                    )}
                  </div>

                  {/* Confidence + expand */}
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <div className="text-right">
                      <p className="text-[9px] font-mono text-[#4d5966]">Conf.</p>
                      <p className="text-[12px] font-mono text-[#e3b341]">{(confidence * 100).toFixed(0)}%</p>
                    </div>
                    <svg
                      width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="#4d5966"
                      className={`transition-transform mt-1 ${isOpen ? 'rotate-180' : ''}`}
                    >
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                    </svg>
                  </div>
                </div>
              </button>

              {/* Expanded detail */}
              {isOpen && (
                <div className="px-4 pb-4 bg-[#0a0e13] border-t border-[#21262d]">
                  <div className="pt-3 grid grid-cols-2 gap-4">

                    {/* Probability bars */}
                    <div>
                      <p className="text-[10px] font-mono text-[#4d5966] uppercase tracking-widest mb-2">Probabilities</p>
                      <div className="space-y-2">
                        <ProbBar label="1" value={probabilities.home_win} color="#388bfd" />
                        <ProbBar label="X" value={probabilities.draw} color="#e3b341" />
                        <ProbBar label="2" value={probabilities.away_win} color="#f85149" />
                        <div className="h-px bg-[#21262d] my-1" />
                        <ProbBar label="+2.5" value={probabilities.over_2_5} color="#00ff88" />
                        <ProbBar label="GG" value={probabilities.btts} color="#a855f7" />
                      </div>
                    </div>

                    {/* xG + Form */}
                    <div>
                      <p className="text-[10px] font-mono text-[#4d5966] uppercase tracking-widest mb-2">Expected Goals</p>
                      <div className="bg-[#161b22] border border-[#21262d] rounded-lg p-2.5 mb-3">
                        <div className="flex justify-between items-center mb-1">
                          <span className="text-[10px] font-mono text-[#4d5966]">{fixture.home_team.split(' ')[0]}</span>
                          <span className="text-[14px] font-display font-700 text-[#e6edf3]">
                            {result.expected_goals.home}
                          </span>
                        </div>
                        <div className="flex justify-between items-center mb-1">
                          <span className="text-[10px] font-mono text-[#4d5966]">{fixture.away_team.split(' ')[0]}</span>
                          <span className="text-[14px] font-display font-700 text-[#e6edf3]">
                            {result.expected_goals.away}
                          </span>
                        </div>
                        <div className="flex justify-between items-center pt-1 border-t border-[#21262d]">
                          <span className="text-[10px] font-mono text-[#4d5966]">Total xG</span>
                          <span className="text-[12px] font-mono text-[#00ff88]">
                            {result.expected_goals.total}
                          </span>
                        </div>
                      </div>

                      {/* Form */}
                      {team_form && (
                        <div>
                          <p className="text-[10px] font-mono text-[#4d5966] uppercase tracking-widest mb-1.5">Form</p>
                          <div className="space-y-1.5">
                            <div className="flex items-center justify-between">
                              <span className="text-[10px] font-mono text-[#8b949e] truncate mr-2">{fixture.home_team.split(' ')[0]}</span>
                              <FormBadge form={team_form.home} />
                            </div>
                            <div className="flex items-center justify-between">
                              <span className="text-[10px] font-mono text-[#8b949e] truncate mr-2">{fixture.away_team.split(' ')[0]}</span>
                              <FormBadge form={team_form.away} />
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Edge highlights */}
                  {edge && Object.values(edge).some(v => v > 0.05) && (
                    <div className="mt-3 bg-[#00ff88]/5 border border-[#00ff88]/15 rounded-lg p-2.5">
                      <p className="text-[10px] font-mono text-[#00ff88] mb-1.5 uppercase tracking-widest">Value Opportunities</p>
                      <div className="flex flex-wrap gap-1.5">
                        {Object.entries(edge)
                          .filter(([, v]) => v > 0.03)
                          .sort((a, b) => b[1] - a[1])
                          .map(([market, edgeVal]) => (
                            <span key={market} className="text-[10px] font-mono text-[#3fb950] bg-[#3fb950]/10 px-2 py-0.5 rounded">
                              {market === 'home' ? '1 (Home Win)' : market === 'draw' ? 'X (Draw)' : '2 (Away Win)'}
                              {' '}+{(edgeVal * 100).toFixed(1)}%
                            </span>
                          ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Footer */}
      <div className="px-4 py-2.5 border-t border-[#21262d] bg-[#161b22] flex items-center justify-between">
        <span className="text-[10px] font-mono text-[#4d5966]">
          {data.results.filter(r => r.recommendation).length} recommendations
        </span>
        <span className="text-[10px] font-mono text-[#4d5966]">
          Avg confidence: {(data.results.reduce((s, r) => s + r.confidence, 0) / data.results.length * 100).toFixed(0)}%
        </span>
      </div>
    </div>
  );
}
