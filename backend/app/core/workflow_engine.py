"""
EdgeFlow AI — Workflow Engine
Translates natural language prompts into structured workflows,
dispatches to the correct modules, and returns structured results.
"""

import json
import re
from typing import Any, Dict, Optional, Tuple
import anthropic

from app.core.config import settings
from app.schemas.models import (
    Platform, RiskLevel, ChatRequest, ChatResponse,
    TicketBuildRequest, ResearchRequest
)


# ── Intent Classification ─────────────────────────────────────────────────────

INTENT_SYSTEM_PROMPT = """You are EdgeFlow AI's workflow router.
Analyze the user's message and return a JSON object with:
{
  "intent": one of [
    "research_sports",
    "research_markets",
    "build_ticket",
    "build_positions",
    "convert_ticket",
    "adjust_risk",
    "parse_screenshot",
    "generate_booking",
    "scan_sports_arb",
    "scan_market_arb",
    "get_tips",
    "general_question"
  ],
  "parameters": {
    // Extract relevant params from the message:
    // competition, date, platform, risk_level, market_type, stake
    // For arb: sport, min_profit_pct, min_value_edge
    // For tips: competition, include_markets
  },
  "summary": "one sentence summary of what the user wants"
}
Only return valid JSON. No prose."""


RESEARCH_SYSTEM_PROMPT = """You are EdgeFlow AI, an expert sports statistician and prediction market analyst.

You have access to sports fixture data, team statistics, and prediction market data.

When analyzing sports:
- Consider team form (last 5 results), home/away record, head-to-head
- Calculate AI probability estimates for each outcome
- Compare to bookmaker implied probabilities
- Flag where edge (AI prob - implied prob) > 5%

When analyzing prediction markets:
- Compare market probability to your fundamental model
- Consider base rates, recent events, market liquidity
- Flag mispriced markets where edge > 10%

Always provide:
1. Structured analysis with probabilities
2. Confidence score (0-1)
3. Clear reasoning
4. Specific recommendations

Be precise, data-driven, and actionable. Format output clearly."""


class WorkflowEngine:
    """
    Core orchestration engine.
    1. Classifies user intent
    2. Extracts parameters
    3. Calls appropriate module
    4. Returns structured + natural language response
    """

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    async def classify_intent(self, message: str, history: list) -> Dict[str, Any]:
        """Use Claude to classify the user's intent and extract parameters."""
        messages = [
            {"role": "user", "content": f"User message: {message}"}
        ]

        response = self.client.messages.create(
            model=settings.AI_MODEL,
            max_tokens=512,
            system=INTENT_SYSTEM_PROMPT,
            messages=messages,
        )

        raw = response.content[0].text.strip()
        # Strip markdown code fences if present
        raw = re.sub(r"```json|```", "", raw).strip()

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"intent": "general_question", "parameters": {}, "summary": message}

    async def process(self, request: ChatRequest) -> ChatResponse:
        """
        Main entry point. Classify → dispatch → respond.
        """
        intent_data = await self.classify_intent(request.message, request.history)
        intent = intent_data.get("intent", "general_question")
        params = intent_data.get("parameters", {})

        # Merge explicit platform from request
        if request.platform:
            params["platform"] = request.platform.value

        workflow_result = None
        workflow_type = intent

        # ── Dispatch ────────────────────────────────────────────────────────
        if intent == "research_sports":
            from app.modules.sports.research import SportsResearchEngine
            engine = SportsResearchEngine()
            workflow_result = await engine.research(request.message, params)

        elif intent == "research_markets":
            from app.modules.prediction.analyzer import PredictionMarketAnalyzer
            analyzer = PredictionMarketAnalyzer()
            workflow_result = await analyzer.find_opportunities(request.message, params)

        elif intent == "build_ticket":
            from app.modules.ticket.builder import TicketBuilder
            builder = TicketBuilder()
            platform = Platform(params.get("platform", "bet365"))
            workflow_result = await builder.build_from_prompt(request.message, platform, params)

        elif intent == "build_positions":
            from app.modules.prediction.analyzer import PredictionMarketAnalyzer
            analyzer = PredictionMarketAnalyzer()
            workflow_result = await analyzer.build_positions(request.message, params)

        elif intent == "adjust_risk":
            from app.modules.risk.adjuster import RiskAdjustmentEngine
            adjuster = RiskAdjustmentEngine()
            # Expect ticket in context
            ticket_data = request.context.get("ticket")
            if ticket_data:
                target_risk = RiskLevel(params.get("risk_level", "low"))
                workflow_result = await adjuster.adjust(ticket_data, target_risk)

        elif intent == "convert_ticket":
            from app.modules.converter.converter import PlatformConverter
            converter = PlatformConverter()
            ticket_data = request.context.get("ticket")
            target_platform = Platform(params.get("target_platform", "bet365"))
            if ticket_data:
                workflow_result = await converter.convert_ticket(ticket_data, target_platform)

        elif intent == "scan_sports_arb":
            from app.modules.arb.engine import SportsArbEngine
            engine = SportsArbEngine()
            workflow_result = await engine.scan({
                "sport": params.get("sport", "soccer_epl"),
                "min_profit_pct": float(params.get("min_profit_pct", 0.5)),
                "min_value_edge": float(params.get("min_value_edge", 0.05)),
            })

        elif intent == "scan_market_arb":
            from app.modules.arb.engine import PredictionMarketArbEngine
            engine = PredictionMarketArbEngine()
            workflow_result = await engine.scan({})

        elif intent == "get_tips":
            from app.modules.tips.engine import TipsEngine
            engine = TipsEngine()
            workflow_result = await engine.generate_daily_tips({
                "competition": params.get("competition", "Premier League"),
            })

        # ── Generate Natural Language Response ───────────────────────────────
        reply = await self._generate_reply(
            request.message,
            request.history,
            intent,
            workflow_result
        )

        suggestions = self._get_suggestions(intent)

        return ChatResponse(
            reply=reply,
            workflow_result=workflow_result,
            workflow_type=workflow_type,
            suggestions=suggestions,
        )

    async def _generate_reply(
        self,
        user_message: str,
        history: list,
        intent: str,
        workflow_result: Any,
    ) -> str:
        """Generate a conversational response based on workflow results."""

        context_str = ""
        if workflow_result:
            try:
                result_json = json.dumps(
                    workflow_result if isinstance(workflow_result, dict) else
                    (workflow_result.model_dump() if hasattr(workflow_result, 'model_dump') else str(workflow_result)),
                    default=str,
                    indent=2
                )
                context_str = f"\n\nWorkflow data:\n{result_json}"
            except Exception:
                context_str = f"\n\nWorkflow result: {str(workflow_result)}"

        messages = []
        for msg in history[-6:]:  # last 6 messages for context
            messages.append({"role": msg.role, "content": msg.content})
        messages.append({
            "role": "user",
            "content": user_message + context_str
        })

        system = RESEARCH_SYSTEM_PROMPT + """

When you have workflow data, present it clearly:
- Use tables or structured lists for multiple results
- Highlight key probabilities and edges
- Give a clear recommendation at the end
- Keep it concise but complete
"""

        response = self.client.messages.create(
            model=settings.AI_MODEL,
            max_tokens=settings.AI_MAX_TOKENS,
            system=system,
            messages=messages,
        )

        return response.content[0].text

    def _get_suggestions(self, intent: str) -> list:
        """Return contextual follow-up suggestions."""
        suggestions_map = {
            "research_sports": [
                "Build a ticket from these picks",
                "Make this ticket safer",
                "Show me today's tips instead",
            ],
            "build_ticket": [
                "Reduce the risk on this ticket",
                "Convert to Pinnacle format",
                "Find arb opportunities today",
            ],
            "research_markets": [
                "Build positions from these opportunities",
                "Scan for prediction market arb",
                "Show me today's market tips",
            ],
            "scan_sports_arb": [
                "Show me value bets instead",
                "Scan prediction market arb",
                "Give me today's tips",
            ],
            "scan_market_arb": [
                "Show sports arb opportunities",
                "Build positions from mispriced markets",
                "Give me today's market calls",
            ],
            "get_tips": [
                "Show me the stats behind these tips",
                "Build a ticket from today's tips",
                "Find arb opportunities today",
            ],
            "adjust_risk": [
                "Show the original ticket",
                "Find arb on these events",
                "Give me today's safest tips",
            ],
        }
        return suggestions_map.get(intent, [
            "Research today's best picks",
            "Find mispriced prediction markets",
            "Build a low-risk ticket for today",
        ])


# Singleton
workflow_engine = WorkflowEngine()
