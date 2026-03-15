'use client';

import { useState, useRef, useEffect, useCallback } from 'react';
import Anthropic from 'anthropic';
import MessageBubble from './MessageBubble';
import TicketCard from '../ticket/TicketCard';
import ResearchCard from '../research/ResearchCard';
import MarketCard from '../markets/MarketCard';
import ArbCard from '../arb/ArbCard';
import TipsCard from '../tips/TipsCard';
import SidePanel from './SidePanel';
import Toolbar from './Toolbar';
import SuggestionChips from './SuggestionChips';

// ── Types ─────────────────────────────────────────────────────────────────────

export type MessageRole = 'user' | 'assistant';

export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  timestamp: Date;
  workflowType?: string;
  workflowResult?: any;
  isStreaming?: boolean;
}

interface ConversationContext {
  currentTicket?: any;
  currentPlatform?: string;
  lastWorkflowType?: string;
}

// ── System prompt ─────────────────────────────────────────────────────────────

const SYSTEM_PROMPT = `You are EdgeFlow AI, an elite sports and prediction market research assistant.

You help users:
1. Research sports fixtures with statistics-backed analysis (form, H2H, goals averages, probabilities)
2. Find mispriced prediction market opportunities (comparing market vs AI probability)
3. Build structured betting tickets and prediction market positions
4. Convert tickets between sportsbook platforms (Bet365, Pinnacle, DraftKings, FanDuel, Stake, 1xBet)
5. Adjust ticket risk levels (swap markets: e.g. Home Win → Double Chance, Over 2.5 → Over 1.5)
6. Parse uploaded betting slip screenshots

Your responses are precise, data-driven, and structured.

When presenting research results, always include:
- AI probability estimates
- Market implied probability (where available)
- Edge percentage (difference)
- Confidence score
- Clear recommendation

When building tickets, structure them clearly with:
- Event name
- Market selected
- Odds
- AI probability

When presenting prediction market opportunities, show:
- Market title
- Market probability vs AI probability
- Edge %
- Side (YES/NO)
- Suggested stake %

Always wrap structured data in <data> tags followed by the JSON type, so the UI can render it.
For example:
<data type="ticket">{"selections": [...]}</data>
<data type="research">{"results": [...]}</data>
<data type="markets">{"opportunities": [...]}</data>
<data type="positions">{"positions": [...]}</data>

After any data block, give a brief conversational summary.

Platform shortcuts: "bet365", "pinnacle", "draftkings", "fanduel", "stake", "1xbet", "polymarket", "kalshi"
Risk levels: "low", "medium", "high"

7. Find ARBITRAGE — true arb (guaranteed profit) and value bets across bookmakers
8. Scan PREDICTION MARKET ARB — same event priced differently on Polymarket vs Kalshi
9. Generate clean daily TIPS — best picks in plain language with confidence stars

ARBITRAGE: True arb = sum of best implied probs < 100% = guaranteed profit. Value bet = one book offering significantly better odds than consensus. Prediction market arb = buy YES on cheaper platform, NO on more expensive.

TIPS: Plain English. "Bet X @ Y odds." One reason. Stars (1-5). Risk level. Parlay of the Day. Fade of the Day.

Be direct and confident. Lead with the data. For tips, be punchy and human.`;

// ── Mock data generators ──────────────────────────────────────────────────────

function generateMockResearch() {
  return {
    date: new Date().toISOString().split('T')[0],
    competition: 'Premier League',
    fixtures_analyzed: 3,
    results: [
      {
        fixture: { id: '1001', home_team: 'Arsenal', away_team: 'Manchester United', competition: 'Premier League', kickoff: '2025-01-15T20:00:00Z' },
        probabilities: { home_win: 0.54, draw: 0.24, away_win: 0.22, over_2_5: 0.61, btts: 0.58 },
        expected_goals: { home: 1.8, away: 0.9, total: 2.7 },
        market_odds: { '1x2': { '1': 1.72, 'X': 3.60, '2': 4.80 } },
        edge: { home: 0.12, draw: -0.03, away: -0.01 },
        team_form: { home: 'WWWDW', away: 'WDLLW' },
        recommendation: 'Home Win (Edge: +12.0%)',
        confidence: 0.82,
      },
      {
        fixture: { id: '1002', home_team: 'Liverpool', away_team: 'Manchester City', competition: 'Premier League', kickoff: '2025-01-15T21:00:00Z' },
        probabilities: { home_win: 0.44, draw: 0.27, away_win: 0.29, over_2_5: 0.72, btts: 0.64 },
        expected_goals: { home: 1.6, away: 1.4, total: 3.0 },
        market_odds: { '1x2': { '1': 2.10, 'X': 3.40, '2': 3.30 } },
        edge: { home: 0.09, draw: -0.02, away: -0.01 },
        team_form: { home: 'WWDWW', away: 'WWWWL' },
        recommendation: 'Over 2.5 Goals (Edge: +8.0%)',
        confidence: 0.76,
      },
      {
        fixture: { id: '1003', home_team: 'Bayern Munich', away_team: 'Borussia Dortmund', competition: 'Bundesliga', kickoff: '2025-01-15T19:45:00Z' },
        probabilities: { home_win: 0.58, draw: 0.22, away_win: 0.20, over_2_5: 0.74, btts: 0.67 },
        expected_goals: { home: 2.1, away: 1.1, total: 3.2 },
        market_odds: { '1x2': { '1': 1.55, 'X': 4.00, '2': 5.50 } },
        edge: { home: 0.10, draw: -0.03, away: -0.02 },
        team_form: { home: 'WWWWW', away: 'WDWLW' },
        recommendation: 'Home Win (Edge: +10.0%)',
        confidence: 0.88,
      },
    ],
  };
}

function generateMockTicket(platform = 'bet365') {
  return {
    id: 'EF-A3F9C1',
    platform,
    selections: [
      { event: 'Arsenal vs Manchester United', home_team: 'Arsenal', away_team: 'Manchester United', market: platform === 'pinnacle' ? 'Home' : '1', odds: 1.72, probability: 0.54, edge_pct: 12.0, risk_level: 'low' },
      { event: 'Bayern Munich vs Borussia Dortmund', home_team: 'Bayern Munich', away_team: 'Borussia Dortmund', market: platform === 'pinnacle' ? 'Over 2.5' : 'Over 2.5 Goals', odds: 1.65, probability: 0.61, edge_pct: 8.0, risk_level: 'low' },
      { event: 'Liverpool vs Manchester City', home_team: 'Liverpool', away_team: 'Manchester City', market: platform === 'pinnacle' ? 'BTTS Yes' : 'Both Teams To Score', odds: 1.80, probability: 0.64, edge_pct: 5.0, risk_level: 'medium' },
    ],
    total_odds: 5.10,
    stake: 10,
    potential_return: 51.00,
    risk_level: 'medium',
    booking_code: 'EF-A3F9C1',
  };
}

function generateMockMarkets() {  return {
    total_markets_analyzed: 12,
    opportunities_found: 3,
    min_edge_threshold: 0.08,
    opportunities: [
      { id: 'poly_001', platform: 'polymarket', title: 'Will the Fed cut rates in March 2025?', market_yes_probability: 0.31, ai_yes_probability: 0.47, edge: 0.16, confidence: 0.74, reasoning: 'Recent inflation data and Fed commentary suggest a higher probability of a cut than markets imply.', volume: 2500000, liquidity: 450000 },
      { id: 'KXFED-25MAR-T4.75', platform: 'kalshi', title: 'Fed Funds Rate Above 4.75% After March Meeting', market_yes_probability: 0.28, ai_yes_probability: 0.41, edge: 0.13, confidence: 0.68, reasoning: 'Correlated with the Polymarket Fed cut market but currently mispriced relative to it.', volume: 340000, liquidity: 85000 },
      { id: 'poly_002', platform: 'polymarket', title: 'Will Bitcoin hit $100K before April 2025?', market_yes_probability: 0.42, ai_yes_probability: 0.55, edge: 0.13, confidence: 0.61, reasoning: 'On-chain metrics, ETF flows, and historical halving cycles suggest a higher probability than current market pricing.', volume: 8700000, liquidity: 1200000 },
    ],
  };
}

function generateMockArb(mode: 'sports' | 'markets' = 'sports') {
  if (mode === 'markets') {
    return {
      markets_scanned: 8, pairs_matched: 4,
      true_arbs: [{
        type: 'prediction_arb', event: 'Will the Fed cut rates in March 2025?', profit_pct: 7.0,
        legs: [
          { platform: 'polymarket', side: 'YES', price: 0.31, stake: 38.75 },
          { platform: 'kalshi',     side: 'NO',  price: 0.62, stake: 61.25 },
        ],
        match_confidence: 0.92,
      }],
      spread_opportunities: [
        { event: 'Bitcoin hits $100K before April 2025?', spread_pct: 4.0, polymarket_yes: 42, kalshi_yes: 46, buy_yes_on: 'polymarket', buy_no_on: 'kalshi', match_confidence: 0.85 },
        { event: 'US recession in 2025?', spread_pct: 4.0, polymarket_yes: 29, kalshi_yes: 33, buy_yes_on: 'polymarket', buy_no_on: 'kalshi', match_confidence: 0.79 },
      ],
      summary: { true_arb_count: 1, spread_count: 2, best_profit_pct: 7.0, best_spread_pct: 4.0 },
    };
  }
  return {
    sport: 'Premier League', scanned_events: 4, bookmakers_checked: 8,
    true_arbs: [{
      event: 'Bayern Munich vs RB Leipzig', competition: 'Bundesliga', kickoff: '2025-01-15T17:30:00Z',
      type: 'true_arb', profit_pct: 1.8, total_implied: 0.982, guaranteed_profit_per_100: 1.8,
      legs: [
        { outcome: 'Bayern Munich', bookmaker: 'Betway',  odds: 2.12, implied_prob_pct: 47.2, stake: 47.20 },
        { outcome: 'Draw',          bookmaker: 'Betway',  odds: 4.50, implied_prob_pct: 22.2, stake: 22.22 },
        { outcome: 'RB Leipzig',    bookmaker: 'FanDuel', odds: 3.50, implied_prob_pct: 28.6, stake: 28.57 },
      ],
    }],
    value_bets: [
      { event: 'Arsenal vs Chelsea', competition: 'Premier League', kickoff: '2025-01-15T20:00:00Z', type: 'value_bet', outcome: 'Arsenal',   bookmaker: 'Bwin',    odds: 2.20, consensus_prob_pct: 49.3, book_implied_prob_pct: 45.5, edge_pct: 8.4 },
      { event: 'Arsenal vs Chelsea', competition: 'Premier League', kickoff: '2025-01-15T20:00:00Z', type: 'value_bet', outcome: 'Chelsea',   bookmaker: 'Bwin',    odds: 3.80, consensus_prob_pct: 28.1, book_implied_prob_pct: 26.3, edge_pct: 7.2 },
      { event: 'Liverpool vs Tottenham', competition: 'Premier League', kickoff: '2025-01-15T15:00:00Z', type: 'value_bet', outcome: 'Tottenham', bookmaker: 'Caesars', odds: 5.50, consensus_prob_pct: 20.6, book_implied_prob_pct: 18.2, edge_pct: 6.1 },
    ],
    summary: { true_arb_count: 1, value_bet_count: 3, best_profit_pct: 1.8, best_edge_pct: 8.4 },
  };
}

function generateMockTips() {
  const today = new Date().toISOString().split('T')[0];
  return {
    headline: `Today's Best Bets — ${today}`,
    parlay_of_day: {
      name: 'The Safe Three',
      legs: [
        { pick: 'Arsenal to Win',     odds: 1.72, reason: '5 wins in last 5 at home' },
        { pick: 'Bayern Munich to Win', odds: 1.55, reason: 'WWWWW form, dominant at home' },
        { pick: 'Over 2.5 Goals — Liverpool vs Man City', odds: 1.65, reason: '3.0 combined xG' },
      ],
      total_odds: 4.63, confidence: 3, risk: 'medium',
    },
    tips: [
      { id: 'tip_001', category: 'sport', pick: 'Arsenal to Win', event: 'Arsenal vs Man United', competition: 'Premier League', odds: 1.72, confidence: 4, risk: 'low', reason: "Arsenal haven't lost at home in 8 games. Man Utd scored in only 2 of last 5 away trips.", tag: 'Home banker' },
      { id: 'tip_002', category: 'sport', pick: 'Over 2.5 Goals', event: 'Liverpool vs Man City', competition: 'Premier League', odds: 1.65, confidence: 4, risk: 'low', reason: 'Combined xG of 3.0. Both teams scored in 7 of last 8 H2H.', tag: 'Goals game' },
      { id: 'tip_003', category: 'sport', pick: 'Bayern Munich to Win', event: 'Bayern vs Dortmund', competition: 'Bundesliga', odds: 1.55, confidence: 5, risk: 'low', reason: 'Bayern unbeaten at home this season. Dortmund missing 2 key midfielders.', tag: 'Banker' },
    ],
    market_calls: [
      { id: 'mc_001', platform: 'Polymarket', pick: 'YES — Fed cuts rates in March', current_price: '31¢', ai_target: '47¢', confidence: 3, risk: 'medium', reason: 'Market underpricing a cut. Fed language shifted dovish last 3 press conferences.', tag: 'Underpriced YES' },
      { id: 'mc_002', platform: 'Kalshi',     pick: 'YES — Bitcoin reaches $100K',   current_price: '42¢', ai_target: '55¢', confidence: 3, risk: 'medium', reason: 'ETF inflows at record pace. Halving cycle historically bullish in Q1.',           tag: 'Momentum play' },
    ],
    fade_of_day: { pick: 'Over 3.5 Goals — Liverpool vs Man City', reason: 'Both teams under 3.5 in 6 of last 8 H2H. Fade the hype.', tag: 'Trap bet' },
    generated_at: today,
    beta_disclaimer: 'EdgeFlow AI is in beta. Tips are AI-generated research aids, not financial advice. Please gamble responsibly.',
  };
}

// ── Intent detection ──────────────────────────────────────────────────────────

function detectIntent(message: string): string {
  const lower = message.toLowerCase();
  if (lower.includes('arb') || lower.includes('arbitrage') || lower.includes('sure bet') || lower.includes('guaranteed')) {
    if (lower.includes('market') || lower.includes('polymarket') || lower.includes('kalshi') || lower.includes('prediction')) return 'scan_market_arb';
    return 'scan_sports_arb';
  }
  if (lower.includes('tip') || lower.includes('best bet') || lower.includes('best pick') || lower.includes("today's pick") || lower.includes('what to bet')) return 'get_tips';
  if (lower.includes('ticket') || lower.includes('play') || lower.includes('accumulator') || lower.includes('parlay')) return 'build_ticket';
  if (lower.includes('convert') || lower.includes('format') || lower.includes('pinnacle') || lower.includes('bet365')) return 'convert_ticket';
  if (lower.includes('safe') || lower.includes('risk') || lower.includes('safer') || lower.includes('low risk')) return 'adjust_risk';
  if (lower.includes('market') || lower.includes('polymarket') || lower.includes('kalshi') || lower.includes('mispriced') || lower.includes('prediction')) return 'research_markets';
  if (lower.includes('research') || lower.includes('fixtures') || lower.includes('stats') || lower.includes('form') || lower.includes('today')) return 'research_sports';
  return 'general';
}

// ── Main component ────────────────────────────────────────────────────────────

export default function EdgeFlowApp() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [context, setContext] = useState<ConversationContext>({});
  const [sidePanelOpen, setSidePanelOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<'sports' | 'markets'>('sports');
  const [showSuggestions, setShowSuggestions] = useState(true);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const clientRef = useRef<Anthropic | null>(null);

  // Init Anthropic client
  useEffect(() => {
    clientRef.current = new Anthropic({
      apiKey: process.env.NEXT_PUBLIC_ANTHROPIC_API_KEY || '',
      dangerouslyAllowBrowser: true,
    });
  }, []);

  // Scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const addMessage = useCallback((msg: Omit<ChatMessage, 'id' | 'timestamp'>) => {
    const newMsg: ChatMessage = {
      ...msg,
      id: Math.random().toString(36).slice(2),
      timestamp: new Date(),
    };
    setMessages(prev => [...prev, newMsg]);
    return newMsg.id;
  }, []);

  const updateMessage = useCallback((id: string, updates: Partial<ChatMessage>) => {
    setMessages(prev => prev.map(m => m.id === id ? { ...m, ...updates } : m));
  }, []);

  // ── Build workflow data based on intent ───────────────────────────────────

  const buildWorkflowContext = useCallback((message: string, intent: string) => {
    let workflowResult: any = null;
    let workflowType = intent;
    let contextMsg = '';

    if (intent === 'research_sports') {
      workflowResult = generateMockResearch();
      contextMsg = `\n\nHere is the research data:\n${JSON.stringify(workflowResult, null, 2)}`;
    } else if (intent === 'build_ticket') {
      const platform = message.toLowerCase().includes('pinnacle') ? 'pinnacle'
        : message.toLowerCase().includes('draftkings') ? 'draftkings'
        : 'bet365';
      workflowResult = { ticket: generateMockTicket(platform) };
      contextMsg = `\n\nTicket data:\n${JSON.stringify(workflowResult, null, 2)}`;
    } else if (intent === 'convert_ticket') {
      const targetPlatform = message.toLowerCase().includes('pinnacle') ? 'pinnacle'
        : message.toLowerCase().includes('draftkings') ? 'draftkings'
        : message.toLowerCase().includes('fanduel') ? 'fanduel'
        : 'bet365';
      workflowResult = {
        original_platform: context.currentTicket?.platform || 'bet365',
        target_platform: targetPlatform,
        ticket: generateMockTicket(targetPlatform),
        mapping_success_rate: 1.0,
        unmapped_markets: [],
      };
      contextMsg = `\n\nConverted ticket:\n${JSON.stringify(workflowResult, null, 2)}`;
    } else if (intent === 'adjust_risk') {
      const original = context.currentTicket || generateMockTicket();
      const adjusted = {
        ...original,
        selections: original.selections.map((s: any) => ({
          ...s,
          market: s.market === '1' ? '1X' : s.market === 'Both Teams To Score' ? 'Over 0.5 Goals' : s.market,
          odds: parseFloat((s.odds * 0.72).toFixed(2)),
          risk_level: 'low',
        })),
        total_odds: parseFloat((original.total_odds * 0.72).toFixed(2)),
        risk_level: 'low',
      };
      workflowResult = {
        original_ticket: original,
        adjusted_ticket: adjusted,
        changes: original.selections.map((s: any) => ({
          event: s.event,
          original_market: s.market,
          new_market: s.market === '1' ? '1X' : s.market === 'Both Teams To Score' ? 'Over 0.5 Goals' : s.market,
          reason: 'Downgraded for low risk profile',
        })),
        summary: `Adjusted ${original.selections.length} selections to low risk. Odds reduced from ${original.total_odds}x to ${adjusted.total_odds}x.`,
      };
      contextMsg = `\n\nRisk-adjusted ticket:\n${JSON.stringify(workflowResult, null, 2)}`;
    } else if (intent === 'research_markets') {
      workflowResult = generateMockMarkets();
      contextMsg = `\n\nMarket data:\n${JSON.stringify(workflowResult, null, 2)}`;
    } else if (intent === 'scan_sports_arb') {
      const isMarkets = message.toLowerCase().includes('market') || message.toLowerCase().includes('polymarket') || message.toLowerCase().includes('kalshi');
      workflowResult = generateMockArb(isMarkets ? 'markets' : 'sports');
      contextMsg = `\n\nArbitrage scan results:\n${JSON.stringify(workflowResult, null, 2)}`;
    } else if (intent === 'scan_market_arb') {
      workflowResult = generateMockArb('markets');
      contextMsg = `\n\nPrediction market arb results:\n${JSON.stringify(workflowResult, null, 2)}`;
    } else if (intent === 'get_tips') {
      workflowResult = generateMockTips();
      contextMsg = `\n\nToday's tips data:\n${JSON.stringify(workflowResult, null, 2)}`;
    }

    return { workflowResult, workflowType, contextMsg };
  }, [context]);

  // ── Send message ──────────────────────────────────────────────────────────

  const sendMessage = useCallback(async (messageText?: string) => {
    const text = (messageText || input).trim();
    if (!text || isLoading || !clientRef.current) return;

    setInput('');
    setIsLoading(true);
    setShowSuggestions(false);

    // Add user message
    addMessage({ role: 'user', content: text });

    // Detect intent and prepare workflow data
    const intent = detectIntent(text);
    const { workflowResult, workflowType, contextMsg } = buildWorkflowContext(text, intent);

    // Add streaming assistant message placeholder
    const assistantId = addMessage({
      role: 'assistant',
      content: '',
      isStreaming: true,
      workflowType,
      workflowResult,
    });

    // Build conversation history for Claude
    const historyMessages = messages.slice(-8).map(m => ({
      role: m.role as 'user' | 'assistant',
      content: m.content,
    }));

    try {
      let fullContent = '';

      const stream = clientRef.current.messages.stream({
        model: 'claude-sonnet-4-20250514',
        max_tokens: 2000,
        system: SYSTEM_PROMPT,
        messages: [
          ...historyMessages,
          { role: 'user', content: text + contextMsg },
        ],
      });

      for await (const chunk of stream) {
        if (chunk.type === 'content_block_delta' && chunk.delta.type === 'text_delta') {
          fullContent += chunk.delta.text;
          updateMessage(assistantId, { content: fullContent, isStreaming: true });
        }
      }

      // Final update — stop streaming indicator
      updateMessage(assistantId, { content: fullContent, isStreaming: false });

      // Update context with latest ticket if applicable
      if (workflowResult?.ticket) {
        setContext(prev => ({ ...prev, currentTicket: workflowResult.ticket, lastWorkflowType: workflowType }));
      } else if (workflowResult?.adjusted_ticket) {
        setContext(prev => ({ ...prev, currentTicket: workflowResult.adjusted_ticket, lastWorkflowType: workflowType }));
      }

    } catch (err: any) {
      updateMessage(assistantId, {
        content: `Error: ${err?.message || 'Something went wrong. Check your API key in .env.local'}`,
        isStreaming: false,
      });
    } finally {
      setIsLoading(false);
    }
  }, [input, isLoading, messages, addMessage, updateMessage, buildWorkflowContext]);

  // Handle Enter key
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  // Auto-resize textarea
  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    e.target.style.height = 'auto';
    e.target.style.height = Math.min(e.target.scrollHeight, 180) + 'px';
  };

  return (
    <div className="flex h-screen bg-[#0d1117] overflow-hidden">
      {/* ── Side Panel ── */}
      <SidePanel
        isOpen={sidePanelOpen}
        onClose={() => setSidePanelOpen(false)}
        currentTicket={context.currentTicket}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
      />

      {/* ── Main content ── */}
      <div className="flex flex-col flex-1 min-w-0 relative">

        {/* ── Header ── */}
        <header className="flex-shrink-0 border-b border-[#30363d] bg-[#0d1117]/95 backdrop-blur-sm z-20">
          <div className="flex items-center justify-between px-4 py-3">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setSidePanelOpen(!sidePanelOpen)}
                className="p-1.5 rounded-md hover:bg-[#21262d] transition-colors text-[#8b949e] hover:text-[#e6edf3]"
              >
                <svg width="16" height="16" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 6h16M4 12h16M4 18h16" />
                </svg>
              </button>

              <div className="flex items-center gap-2">
                {/* Logo mark */}
                <div className="relative w-7 h-7">
                  <div className="absolute inset-0 rounded-md bg-[#00ff88]/10 border border-[#00ff88]/30" />
                  <div className="absolute inset-1 flex items-center justify-center">
                    <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
                      <path d="M2 10L6 4L9 7L12 2" stroke="#00ff88" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
                      <circle cx="12" cy="2" r="1.5" fill="#00ff88"/>
                    </svg>
                  </div>
                </div>
                <span className="font-display font-700 text-[15px] text-[#e6edf3] tracking-tight">EdgeFlow</span>
                <span className="text-[#00ff88] font-display font-700 text-[15px] tracking-tight">AI</span>
              </div>

              <span className="hidden sm:flex items-center gap-1.5 text-[11px] font-mono text-[#4d5966] border-l border-[#30363d] pl-3">
                <span className="w-1.5 h-1.5 rounded-full bg-[#00ff88] animate-pulse-slow" />
                Live
              </span>
            </div>

            <Toolbar
              onClear={() => { setMessages([]); setShowSuggestions(true); setContext({}); }}
              onUpload={() => addMessage({ role: 'user', content: '📎 Screenshot uploaded. Parsing betting slip...' })}
              hasMessages={messages.length > 0}
            />
          </div>
        </header>

        {/* ── Messages area ── */}
        <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">

          {/* Welcome screen */}
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center min-h-[60vh] text-center px-4">
              <div className="relative mb-8">
                <div className="w-16 h-16 rounded-2xl bg-[#00ff88]/5 border border-[#00ff88]/20 flex items-center justify-center mx-auto mb-4">
                  <svg width="28" height="28" viewBox="0 0 28 28" fill="none">
                    <path d="M4 20L10 8L16 13L22 4" stroke="#00ff88" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                    <circle cx="22" cy="4" r="3" fill="#00ff88"/>
                    <path d="M4 24h20" stroke="#30363d" strokeWidth="1.5" strokeLinecap="round"/>
                  </svg>
                </div>
                <h1 className="font-display text-3xl font-800 text-[#e6edf3] mb-2 tracking-tight">
                  EdgeFlow AI
                </h1>
                <p className="text-[#8b949e] text-sm font-mono max-w-sm leading-relaxed">
                  Sports & prediction market intelligence.<br/>
                  Research, build, convert, optimize.
                </p>
              </div>

              {showSuggestions && (
                <SuggestionChips onSelect={sendMessage} />
              )}
            </div>
          )}

          {/* Message list */}
          {messages.map((message) => (
            <div key={message.id} className="message-enter">
              <MessageBubble message={message} />

              {/* Render workflow results as cards below assistant messages */}
              {message.role === 'assistant' && message.workflowResult && !message.isStreaming && (
                <div className="mt-3 ml-9">
                  {(message.workflowType === 'research_sports') && message.workflowResult.results && (
                    <ResearchCard data={message.workflowResult} />
                  )}
                  {(message.workflowType === 'build_ticket' || message.workflowType === 'convert_ticket' || message.workflowType === 'adjust_risk') && (
                    <TicketCard
                      ticket={message.workflowResult.ticket || message.workflowResult.adjusted_ticket}
                      changes={message.workflowResult.changes}
                      original={message.workflowResult.original_ticket}
                    />
                  )}
                  {(message.workflowType === 'research_markets') && message.workflowResult.opportunities && (
                    <MarketCard data={message.workflowResult} />
                  )}
                  {(message.workflowType === 'scan_sports_arb') && (
                    <ArbCard data={message.workflowResult} mode="sports" />
                  )}
                  {(message.workflowType === 'scan_market_arb') && (
                    <ArbCard data={message.workflowResult} mode="markets" />
                  )}
                  {(message.workflowType === 'get_tips') && message.workflowResult.tips && (
                    <TipsCard data={message.workflowResult} />
                  )}
                </div>
              )}
            </div>
          ))}

          {/* Loading indicator */}
          {isLoading && messages[messages.length - 1]?.role === 'user' && (
            <div className="flex gap-2 items-start">
              <div className="w-7 h-7 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/20 flex items-center justify-center flex-shrink-0 mt-0.5">
                <span className="text-[10px] text-[#00ff88] font-mono font-700">EF</span>
              </div>
              <div className="bg-[#161b22] border border-[#30363d] rounded-xl rounded-tl-sm px-3 py-2.5 flex items-center gap-2">
                <div className="flex gap-1">
                  {[0, 1, 2].map(i => (
                    <span
                      key={i}
                      className="w-1.5 h-1.5 rounded-full bg-[#00ff88]/60"
                      style={{ animation: `pulse 1.2s ease-in-out ${i * 0.2}s infinite` }}
                    />
                  ))}
                </div>
                <span className="text-[11px] text-[#4d5966] font-mono">Analyzing...</span>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* ── Input area ── */}
        <div className="flex-shrink-0 border-t border-[#30363d] bg-[#0d1117]/95 backdrop-blur-sm p-3">
          <div className="max-w-3xl mx-auto">
            <div className="relative flex items-end gap-2 bg-[#161b22] border border-[#30363d] rounded-xl p-1 focus-within:border-[#444c56] focus-within:shadow-[0_0_0_1px_#30363d] transition-all">
              <textarea
                ref={inputRef}
                value={input}
                onChange={handleInputChange}
                onKeyDown={handleKeyDown}
                placeholder="Ask EdgeFlow AI... e.g. 'Research today's Champions League fixtures'"
                rows={1}
                className="flex-1 resize-none bg-transparent text-[13px] text-[#e6edf3] placeholder:text-[#4d5966] font-mono outline-none px-3 py-2 leading-relaxed min-h-[38px] max-h-[180px]"
                style={{ scrollbarWidth: 'none' }}
              />
              <button
                onClick={() => sendMessage()}
                disabled={!input.trim() || isLoading}
                className="flex-shrink-0 w-8 h-8 mb-1 mr-1 rounded-lg bg-[#00ff88] hover:bg-[#00e87a] disabled:bg-[#21262d] disabled:cursor-not-allowed flex items-center justify-center transition-all"
              >
                <svg
                  width="14" height="14" viewBox="0 0 14 14" fill="none"
                  className={input.trim() && !isLoading ? 'text-[#0d1117]' : 'text-[#4d5966]'}
                >
                  <path d="M12 7L2 2l2.5 5-2.5 5 10-5z" fill="currentColor"/>
                </svg>
              </button>
            </div>
            <p className="text-center text-[10px] text-[#4d5966] font-mono mt-2">
              Enter to send · Shift+Enter for new line
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
