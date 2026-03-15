'use client';

import { useState } from 'react';

interface TipLeg {
  pick: string;
  odds: number;
  reason: string;
}

interface ParlayOfDay {
  name: string;
  legs: TipLeg[];
  total_odds: number;
  confidence: number;
  risk: string;
}

interface Tip {
  id: string;
  category: string;
  pick: string;
  event: string;
  competition: string;
  odds: number;
  confidence: number;
  risk: string;
  reason: string;
  tag: string;
}

interface MarketCall {
  id: string;
  platform: string;
  pick: string;
  current_price: string;
  ai_target: string;
  confidence: number;
  risk: string;
  reason: string;
  tag: string;
}

interface FadeOfDay {
  pick: string;
  reason: string;
  tag: string;
}

interface TipsData {
  headline: string;
  parlay_of_day?: ParlayOfDay;
  tips: Tip[];
  market_calls?: MarketCall[];
  fade_of_day?: FadeOfDay;
  generated_at: string;
  beta_disclaimer: string;
}

interface Props {
  data: TipsData;
}

const RISK_STYLE: Record<string, { text: string; bg: string; border: string }> = {
  low:    { text: '#3b6d11', bg: 'rgba(99,153,34,0.1)', border: 'rgba(99,153,34,0.3)' },
  medium: { text: '#854f0b', bg: 'rgba(186,117,23,0.1)', border: 'rgba(186,117,23,0.3)' },
  high:   { text: '#a32d2d', bg: 'rgba(163,45,45,0.1)', border: 'rgba(163,45,45,0.3)' },
};

function Stars({ count, max = 5 }: { count: number; max?: number }) {
  return (
    <span style={{ fontSize: 11, letterSpacing: 1 }}>
      {Array.from({ length: max }, (_, i) => (
        <span key={i} style={{ color: i < count ? '#e3b341' : 'var(--color-border-tertiary)' }}>★</span>
      ))}
    </span>
  );
}

function RiskBadge({ risk }: { risk: string }) {
  const s = RISK_STYLE[risk] || RISK_STYLE.medium;
  return (
    <span style={{ fontSize: 10, fontFamily: 'var(--font-mono)', color: s.text, background: s.bg, border: `0.5px solid ${s.border}`, padding: '1px 6px', borderRadius: 4 }}>
      {risk}
    </span>
  );
}

function TagBadge({ tag }: { tag: string }) {
  return (
    <span style={{ fontSize: 10, fontFamily: 'var(--font-mono)', color: 'var(--color-text-secondary)', background: 'var(--color-background-secondary)', border: '0.5px solid var(--color-border-tertiary)', padding: '1px 6px', borderRadius: 4 }}>
      {tag}
    </span>
  );
}

export default function TipsCard({ data }: Props) {
  const [tab, setTab] = useState<'tips' | 'markets' | 'parlay'>('tips');

  const tabs = [
    { key: 'tips',    label: `Picks (${data.tips?.length || 0})` },
    { key: 'parlay',  label: 'Parlay of Day' },
    { key: 'markets', label: `Market Calls (${data.market_calls?.length || 0})` },
  ];

  return (
    <div style={{ background: 'var(--color-background-primary)', border: '0.5px solid var(--color-border-tertiary)', borderRadius: 12, overflow: 'hidden', maxWidth: 560 }}>

      {/* Header */}
      <div style={{ padding: '10px 14px', borderBottom: '0.5px solid var(--color-border-tertiary)', background: 'var(--color-background-secondary)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{ width: 3, height: 18, borderRadius: 2, background: '#534ab7' }} />
          <div style={{ flex: 1 }}>
            <span style={{ fontSize: 13, fontWeight: 500, color: 'var(--color-text-primary)' }}>{data.headline}</span>
          </div>
          <span style={{ fontSize: 10, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)', background: 'var(--color-background-primary)', border: '0.5px solid var(--color-border-tertiary)', padding: '2px 6px', borderRadius: 4 }}>
            Beta
          </span>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', borderBottom: '0.5px solid var(--color-border-tertiary)' }}>
        {tabs.map(t => (
          <button
            key={t.key}
            onClick={() => setTab(t.key as any)}
            style={{
              flex: 1, padding: '8px 4px', fontSize: 11, fontFamily: 'var(--font-mono)',
              color: tab === t.key ? '#534ab7' : 'var(--color-text-tertiary)',
              background: 'transparent', border: 'none', cursor: 'pointer',
              borderBottom: tab === t.key ? '2px solid #534ab7' : '2px solid transparent',
              transition: 'all 0.15s',
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Tips tab */}
      {tab === 'tips' && (
        <div>
          {(data.tips || []).map((tip, i) => (
            <div key={tip.id} style={{ padding: '12px 14px', borderBottom: '0.5px solid var(--color-border-tertiary)' }}>
              <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 10 }}>
                <div style={{ flex: 1, minWidth: 0 }}>
                  {/* Pick */}
                  <p style={{ fontSize: 13, fontWeight: 500, color: 'var(--color-text-primary)', marginBottom: 2 }}>{tip.pick}</p>
                  {/* Event */}
                  <p style={{ fontSize: 11, color: 'var(--color-text-secondary)', fontFamily: 'var(--font-mono)', marginBottom: 6 }}>
                    {tip.event} · {tip.competition}
                  </p>
                  {/* Reason */}
                  <p style={{ fontSize: 12, color: 'var(--color-text-secondary)', lineHeight: 1.5, marginBottom: 6 }}>{tip.reason}</p>
                  {/* Badges */}
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <Stars count={tip.confidence} />
                    <RiskBadge risk={tip.risk} />
                    <TagBadge tag={tip.tag} />
                  </div>
                </div>
                {/* Odds */}
                <div style={{ textAlign: 'right', flexShrink: 0 }}>
                  <p style={{ fontSize: 16, fontWeight: 500, color: '#3fb950', fontFamily: 'var(--font-mono)' }}>{tip.odds}</p>
                  <p style={{ fontSize: 10, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)' }}>odds</p>
                </div>
              </div>
            </div>
          ))}

          {/* Fade of Day */}
          {data.fade_of_day && (
            <div style={{ margin: '0 14px 12px', marginTop: 8, background: 'rgba(163,45,45,0.05)', border: '0.5px solid rgba(163,45,45,0.2)', borderRadius: 8, padding: '10px 12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
                <span style={{ fontSize: 10, fontFamily: 'var(--font-mono)', color: '#a32d2d', textTransform: 'uppercase', letterSpacing: '0.08em' }}>Fade of the Day</span>
                <TagBadge tag={data.fade_of_day.tag} />
              </div>
              <p style={{ fontSize: 12, fontWeight: 500, color: '#a32d2d', marginBottom: 3 }}>🚫 {data.fade_of_day.pick}</p>
              <p style={{ fontSize: 11, color: 'var(--color-text-secondary)', lineHeight: 1.5 }}>{data.fade_of_day.reason}</p>
            </div>
          )}
        </div>
      )}

      {/* Parlay of Day tab */}
      {tab === 'parlay' && data.parlay_of_day && (
        <div style={{ padding: '14px' }}>
          <div style={{ background: 'var(--color-background-secondary)', border: '0.5px solid var(--color-border-tertiary)', borderRadius: 10, overflow: 'hidden' }}>
            <div style={{ padding: '10px 12px', borderBottom: '0.5px solid var(--color-border-tertiary)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div>
                <p style={{ fontSize: 13, fontWeight: 500, color: 'var(--color-text-primary)' }}>{data.parlay_of_day.name}</p>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginTop: 2 }}>
                  <Stars count={data.parlay_of_day.confidence} />
                  <RiskBadge risk={data.parlay_of_day.risk} />
                </div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <p style={{ fontSize: 10, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)' }}>Total odds</p>
                <p style={{ fontSize: 18, fontWeight: 500, color: '#3fb950', fontFamily: 'var(--font-mono)' }}>{data.parlay_of_day.total_odds}x</p>
              </div>
            </div>
            {data.parlay_of_day.legs.map((leg, i) => (
              <div key={i} style={{ padding: '10px 12px', borderBottom: i < data.parlay_of_day!.legs.length - 1 ? '0.5px solid var(--color-border-tertiary)' : 'none', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                <div style={{ flex: 1 }}>
                  <p style={{ fontSize: 12, fontWeight: 500, color: 'var(--color-text-primary)' }}>{leg.pick}</p>
                  <p style={{ fontSize: 11, color: 'var(--color-text-secondary)', marginTop: 2 }}>{leg.reason}</p>
                </div>
                <span style={{ fontSize: 13, fontWeight: 500, color: '#e3b341', fontFamily: 'var(--font-mono)', flexShrink: 0 }}>{leg.odds}</span>
              </div>
            ))}
          </div>
          <p style={{ fontSize: 11, color: 'var(--color-text-tertiary)', marginTop: 10, lineHeight: 1.5 }}>
            ${(10 * data.parlay_of_day.total_odds).toFixed(2)} return on $10 stake.
          </p>
        </div>
      )}

      {/* Market Calls tab */}
      {tab === 'markets' && (
        <div>
          {(data.market_calls || []).map((mc) => (
            <div key={mc.id} style={{ padding: '12px 14px', borderBottom: '0.5px solid var(--color-border-tertiary)' }}>
              <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 10 }}>
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
                    <span style={{ fontSize: 10, fontFamily: 'var(--font-mono)', color: '#534ab7', background: 'rgba(83,74,183,0.1)', border: '0.5px solid rgba(83,74,183,0.25)', padding: '1px 5px', borderRadius: 3 }}>
                      {mc.platform}
                    </span>
                    <TagBadge tag={mc.tag} />
                  </div>
                  <p style={{ fontSize: 13, fontWeight: 500, color: 'var(--color-text-primary)', marginBottom: 4 }}>{mc.pick}</p>
                  <p style={{ fontSize: 12, color: 'var(--color-text-secondary)', lineHeight: 1.5, marginBottom: 6 }}>{mc.reason}</p>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <Stars count={mc.confidence} />
                    <RiskBadge risk={mc.risk} />
                  </div>
                </div>
                <div style={{ textAlign: 'right', flexShrink: 0 }}>
                  <div style={{ background: 'var(--color-background-secondary)', border: '0.5px solid var(--color-border-tertiary)', borderRadius: 8, padding: '6px 10px' }}>
                    <p style={{ fontSize: 10, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)' }}>Now</p>
                    <p style={{ fontSize: 14, fontWeight: 500, color: 'var(--color-text-secondary)', fontFamily: 'var(--font-mono)' }}>{mc.current_price}</p>
                    <p style={{ fontSize: 9, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)', marginTop: 2 }}>AI target</p>
                    <p style={{ fontSize: 13, fontWeight: 500, color: '#3fb950', fontFamily: 'var(--font-mono)' }}>{mc.ai_target}</p>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Footer disclaimer */}
      <div style={{ padding: '8px 14px', borderTop: '0.5px solid var(--color-border-tertiary)', background: 'var(--color-background-secondary)' }}>
        <p style={{ fontSize: 10, color: 'var(--color-text-tertiary)', fontFamily: 'var(--font-mono)', lineHeight: 1.5 }}>
          {data.beta_disclaimer}
        </p>
      </div>
    </div>
  );
}
