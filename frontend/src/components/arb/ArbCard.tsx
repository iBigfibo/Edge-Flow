'use client';

import { useState } from 'react';

interface ArbLeg {
  outcome?: string;
  bookmaker?: string;
  platform?: string;
  side?: string;
  odds?: number;
  price?: number;
  implied_prob_pct?: number;
  stake: number;
}

interface TrueArb {
  event: string;
  competition: string;
  kickoff?: string;
  type: string;
  profit_pct: number;
  legs: ArbLeg[];
  match_confidence?: number;
}

interface ValueBet {
  event: string;
  competition: string;
  kickoff?: string;
  type: string;
  outcome: string;
  bookmaker: string;
  odds: number;
  consensus_prob_pct: number;
  book_implied_prob_pct: number;
  edge_pct: number;
  all_odds?: Record<string, number>;
}

interface SpreadOpp {
  event: string;
  spread_pct: number;
  polymarket_yes: number;
  kalshi_yes: number;
  buy_yes_on: string;
  buy_no_on: string;
  match_confidence: number;
}

interface ArbData {
  sport?: string;
  scanned_events?: number;
  bookmakers_checked?: number;
  true_arbs: TrueArb[];
  value_bets?: ValueBet[];
  spread_opportunities?: SpreadOpp[];
  summary: {
    true_arb_count: number;
    value_bet_count?: number;
    spread_count?: number;
    best_profit_pct: number;
    best_edge_pct?: number;
    best_spread_pct?: number;
  };
}

interface Props {
  data: ArbData;
  mode?: 'sports' | 'markets';
}

function ProfitBadge({ pct }: { pct: number }) {
  const color = pct >= 2 ? '#3fb950' : pct >= 1 ? '#e3b341' : '#8b949e';
  return (
    <div style={{ background: `${color}15`, border: `0.5px solid ${color}30`, borderRadius: 6, padding: '4px 8px', textAlign: 'center' }}>
      <p style={{ fontSize: 10, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)' }}>Profit</p>
      <p style={{ fontSize: 15, fontWeight: 500, color, fontFamily: 'var(--font-mono)' }}>+{pct.toFixed(2)}%</p>
    </div>
  );
}

export default function ArbCard({ data, mode = 'sports' }: Props) {
  const [tab, setTab] = useState<'arb' | 'value' | 'spread'>('arb');
  const [expandedArb, setExpandedArb] = useState<string | null>(
    data.true_arbs[0]?.event || null
  );

  const hasArb    = data.true_arbs.length > 0;
  const hasValue  = (data.value_bets || []).length > 0;
  const hasSpread = (data.spread_opportunities || []).length > 0;

  const tabs = [
    { key: 'arb',    label: `True Arb (${data.summary.true_arb_count})`,   show: true },
    { key: 'value',  label: `Value Bets (${data.summary.value_bet_count || 0})`, show: mode === 'sports' },
    { key: 'spread', label: `Spreads (${data.summary.spread_count || 0})`,  show: mode === 'markets' },
  ].filter(t => t.show);

  return (
    <div style={{ background: 'var(--color-background-primary)', border: '0.5px solid var(--color-border-tertiary)', borderRadius: 12, overflow: 'hidden', maxWidth: 560 }}>

      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '10px 14px', borderBottom: '0.5px solid var(--color-border-tertiary)', background: 'var(--color-background-secondary)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{ width: 3, height: 18, borderRadius: 2, background: '#e3b341' }} />
          <div>
            <span style={{ fontSize: 13, fontWeight: 500, color: 'var(--color-text-primary)' }}>
              {mode === 'sports' ? 'Arbitrage Scanner' : 'Market Arb Scanner'}
            </span>
            {data.sport && (
              <p style={{ fontSize: 11, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)' }}>{data.sport}</p>
            )}
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8, fontSize: 11, fontFamily: 'var(--font-mono)', color: 'var(--color-text-tertiary)' }}>
          {data.scanned_events && <span>{data.scanned_events} events</span>}
          {data.bookmakers_checked && <span>· {data.bookmakers_checked} books</span>}
        </div>
      </div>

      {/* Summary stats */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8, padding: '10px 14px', borderBottom: '0.5px solid var(--color-border-tertiary)' }}>
        {[
          { label: 'True Arbs', value: data.summary.true_arb_count, color: data.summary.true_arb_count > 0 ? '#3fb950' : 'var(--color-text-tertiary)' },
          { label: 'Best Profit', value: `+${data.summary.best_profit_pct.toFixed(2)}%`, color: '#e3b341' },
          { label: mode === 'sports' ? 'Value Bets' : 'Spreads', value: data.summary.value_bet_count || data.summary.spread_count || 0, color: 'var(--color-text-secondary)' },
        ].map(s => (
          <div key={s.label} style={{ background: 'var(--color-background-secondary)', borderRadius: 8, padding: '8px 10px', textAlign: 'center' }}>
            <p style={{ fontSize: 10, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)', marginBottom: 2 }}>{s.label}</p>
            <p style={{ fontSize: 15, fontWeight: 500, color: s.color, fontFamily: 'var(--font-mono)' }}>{s.value}</p>
          </div>
        ))}
      </div>

      {/* Tab bar */}
      <div style={{ display: 'flex', borderBottom: '0.5px solid var(--color-border-tertiary)' }}>
        {tabs.map(t => (
          <button
            key={t.key}
            onClick={() => setTab(t.key as any)}
            style={{
              flex: 1, padding: '8px 4px', fontSize: 11, fontFamily: 'var(--font-mono)',
              color: tab === t.key ? '#e3b341' : 'var(--color-text-tertiary)',
              background: 'transparent', border: 'none', cursor: 'pointer',
              borderBottom: tab === t.key ? '2px solid #e3b341' : '2px solid transparent',
              transition: 'all 0.15s',
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div>
        {/* True Arb tab */}
        {tab === 'arb' && (
          <>
            {!hasArb ? (
              <div style={{ padding: '20px 14px', textAlign: 'center', color: 'var(--color-text-tertiary)', fontSize: 12, fontFamily: 'var(--font-mono)' }}>
                No true arb found right now. Check back soon or lower min profit threshold.
              </div>
            ) : (
              data.true_arbs.map((arb, i) => (
                <div key={i} style={{ borderBottom: '0.5px solid var(--color-border-tertiary)' }}>
                  <button
                    onClick={() => setExpandedArb(expandedArb === arb.event ? null : arb.event)}
                    style={{ width: '100%', padding: '10px 14px', textAlign: 'left', background: 'transparent', border: 'none', cursor: 'pointer' }}
                  >
                    <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 8 }}>
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <p style={{ fontSize: 12, color: 'var(--color-text-primary)', fontFamily: 'var(--font-mono)', marginBottom: 2 }}>{arb.event}</p>
                        <p style={{ fontSize: 10, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)' }}>
                          {arb.competition}
                          {arb.match_confidence && <span style={{ marginLeft: 8 }}>Match confidence: {Math.round(arb.match_confidence * 100)}%</span>}
                        </p>
                        <div style={{ display: 'flex', gap: 6, marginTop: 4 }}>
                          {arb.legs.map((leg, li) => (
                            <span key={li} style={{ fontSize: 10, fontFamily: 'var(--font-mono)', color: 'var(--color-text-secondary)', background: 'var(--color-background-secondary)', border: '0.5px solid var(--color-border-tertiary)', padding: '1px 5px', borderRadius: 4 }}>
                              {leg.outcome || leg.side} @ {leg.odds || leg.price}
                            </span>
                          ))}
                        </div>
                      </div>
                      <ProfitBadge pct={arb.profit_pct} />
                    </div>
                  </button>

                  {expandedArb === arb.event && (
                    <div style={{ padding: '0 14px 12px', background: 'var(--color-background-secondary)' }}>
                      <p style={{ fontSize: 10, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: 8 }}>Stake allocation ($100 total)</p>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                        {arb.legs.map((leg, li) => (
                          <div key={li} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: 'var(--color-background-primary)', border: '0.5px solid var(--color-border-tertiary)', borderRadius: 8, padding: '8px 12px' }}>
                            <div>
                              <p style={{ fontSize: 12, fontWeight: 500, color: 'var(--color-text-primary)', fontFamily: 'var(--font-mono)' }}>
                                {leg.outcome || `${leg.side} on ${leg.platform}`}
                              </p>
                              <p style={{ fontSize: 11, color: 'var(--color-text-secondary)', fontFamily: 'var(--font-mono)', marginTop: 1 }}>
                                {leg.bookmaker || leg.platform}
                                {leg.implied_prob_pct && <span style={{ color: 'var(--color-text-tertiary)', marginLeft: 6 }}>implied {leg.implied_prob_pct}%</span>}
                              </p>
                            </div>
                            <div style={{ textAlign: 'right' }}>
                              <p style={{ fontSize: 14, fontWeight: 500, color: '#e3b341', fontFamily: 'var(--font-mono)' }}>{leg.odds || leg.price}</p>
                              <p style={{ fontSize: 11, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)' }}>stake: ${leg.stake}</p>
                            </div>
                          </div>
                        ))}
                      </div>
                      <div style={{ marginTop: 8, padding: '8px 12px', background: '#3fb95010', border: '0.5px solid #3fb95030', borderRadius: 8 }}>
                        <p style={{ fontSize: 11, color: '#3fb950', fontFamily: 'var(--font-mono)' }}>
                          Guaranteed return: ${(100 * (1 + arb.profit_pct / 100)).toFixed(2)} on $100 staked (+{arb.profit_pct.toFixed(2)}%)
                        </p>
                      </div>
                    </div>
                  )}
                </div>
              ))
            )}
          </>
        )}

        {/* Value Bets tab */}
        {tab === 'value' && (
          <>
            {!hasValue ? (
              <div style={{ padding: '20px 14px', textAlign: 'center', color: 'var(--color-text-tertiary)', fontSize: 12, fontFamily: 'var(--font-mono)' }}>
                No value bets found above threshold.
              </div>
            ) : (
              (data.value_bets || []).map((vb, i) => (
                <div key={i} style={{ padding: '10px 14px', borderBottom: '0.5px solid var(--color-border-tertiary)' }}>
                  <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 8 }}>
                    <div style={{ flex: 1 }}>
                      <p style={{ fontSize: 12, color: 'var(--color-text-primary)', fontFamily: 'var(--font-mono)' }}>{vb.event}</p>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginTop: 3 }}>
                        <span style={{ fontSize: 11, color: 'var(--color-text-secondary)', fontFamily: 'var(--font-mono)', fontWeight: 500 }}>{vb.outcome}</span>
                        <span style={{ fontSize: 10, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)' }}>@ {vb.bookmaker}</span>
                      </div>
                      <div style={{ display: 'flex', gap: 8, marginTop: 4, fontSize: 10, fontFamily: 'var(--font-mono)' }}>
                        <span style={{ color: 'var(--color-text-tertiary)' }}>Consensus: {vb.consensus_prob_pct}%</span>
                        <span style={{ color: 'var(--color-text-tertiary)' }}>Book implies: {vb.book_implied_prob_pct}%</span>
                      </div>
                    </div>
                    <div style={{ textAlign: 'right', flexShrink: 0 }}>
                      <p style={{ fontSize: 15, fontWeight: 500, color: '#388bfd', fontFamily: 'var(--font-mono)' }}>{vb.odds}</p>
                      <p style={{ fontSize: 11, color: '#3fb950', fontFamily: 'var(--font-mono)' }}>+{vb.edge_pct}% edge</p>
                    </div>
                  </div>
                </div>
              ))
            )}
          </>
        )}

        {/* Spread tab */}
        {tab === 'spread' && (
          <>
            {!hasSpread ? (
              <div style={{ padding: '20px 14px', textAlign: 'center', color: 'var(--color-text-tertiary)', fontSize: 12, fontFamily: 'var(--font-mono)' }}>
                No significant spreads found between Polymarket and Kalshi.
              </div>
            ) : (
              (data.spread_opportunities || []).map((sp, i) => (
                <div key={i} style={{ padding: '10px 14px', borderBottom: '0.5px solid var(--color-border-tertiary)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
                    <div style={{ flex: 1 }}>
                      <p style={{ fontSize: 12, color: 'var(--color-text-primary)', fontFamily: 'var(--font-mono)', marginBottom: 4 }}>{sp.event}</p>
                      <div style={{ display: 'flex', gap: 8 }}>
                        <div style={{ background: 'var(--color-background-secondary)', border: '0.5px solid var(--color-border-tertiary)', borderRadius: 6, padding: '4px 8px', textAlign: 'center' }}>
                          <p style={{ fontSize: 9, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)' }}>Polymarket YES</p>
                          <p style={{ fontSize: 13, fontWeight: 500, color: sp.buy_yes_on === 'polymarket' ? '#3fb950' : 'var(--color-text-primary)', fontFamily: 'var(--font-mono)' }}>{sp.polymarket_yes}¢</p>
                        </div>
                        <div style={{ background: 'var(--color-background-secondary)', border: '0.5px solid var(--color-border-tertiary)', borderRadius: 6, padding: '4px 8px', textAlign: 'center' }}>
                          <p style={{ fontSize: 9, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)' }}>Kalshi YES</p>
                          <p style={{ fontSize: 13, fontWeight: 500, color: sp.buy_yes_on === 'kalshi' ? '#3fb950' : 'var(--color-text-primary)', fontFamily: 'var(--font-mono)' }}>{sp.kalshi_yes}¢</p>
                        </div>
                      </div>
                      <p style={{ fontSize: 10, color: 'var(--color-text-secondary)', fontFamily: 'var(--font-mono)', marginTop: 4 }}>
                        Buy YES on {sp.buy_yes_on} · Buy NO on {sp.buy_no_on}
                      </p>
                    </div>
                    <div style={{ background: '#e3b34115', border: '0.5px solid #e3b34130', borderRadius: 6, padding: '4px 8px', textAlign: 'center', flexShrink: 0 }}>
                      <p style={{ fontSize: 9, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)' }}>Spread</p>
                      <p style={{ fontSize: 14, fontWeight: 500, color: '#e3b341', fontFamily: 'var(--font-mono)' }}>{sp.spread_pct}%</p>
                    </div>
                  </div>
                </div>
              ))
            )}
          </>
        )}
      </div>

      {/* Footer */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '8px 14px', borderTop: '0.5px solid var(--color-border-tertiary)', background: 'var(--color-background-secondary)' }}>
        <span style={{ fontSize: 10, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)' }}>
          True arb windows close fast — act quickly
        </span>
        <span style={{ fontSize: 10, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)' }}>
          {data.summary.true_arb_count} arb · {data.summary.value_bet_count || data.summary.spread_count || 0} value
        </span>
      </div>
    </div>
  );
}
