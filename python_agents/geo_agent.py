#!/usr/bin/env python3
"""
GEO AGENT - Generative Engine Optimization: AI Presence Tracking
=================================================================
Track brand presence across ChatGPT, Perplexity, and Gemini.

NOTE: GEO = Generative Engine Optimization (NOT geographic data)

Author: Nadav Digital
Version: 1.0.0
"""

import sys
import json
import time
import hashlib
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from urllib.parse import quote_plus

# Add parent directory for imports
sys.path.insert(0, '/Users/antoniasepulvedagrasins')

from SEO_PROTOCOLS.agents.base_agent import BaseAgent, BRAND_KEYWORDS_MAP, PROPERTY_MAP

# Optional: Web scraping imports
try:
    import requests
    from bs4 import BeautifulSoup
    SCRAPING_AVAILABLE = True
except ImportError:
    SCRAPING_AVAILABLE = False
    print("Warning: requests/bs4 not available. Some GEO features limited.")


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class AIPresenceResult:
    """Result from checking AI presence for a query"""
    platform: str  # chatgpt, perplexity, gemini
    query: str
    brand_mentioned: bool
    mention_count: int
    mention_context: List[str]  # Snippets where brand appears
    citation_included: bool
    citation_url: Optional[str]
    sentiment: str  # positive, neutral, negative
    checked_at: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class CompetitorAnalysis:
    """Competitor comparison in AI responses"""
    query: str
    platform: str
    our_brand_mentioned: bool
    competitors_mentioned: List[Dict[str, Any]]
    our_position: int  # 1 = first mentioned, 0 = not mentioned
    recommendation: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class GEOReport:
    """Complete GEO analysis report"""
    client_name: str
    domain: str
    brand_terms: List[str]
    platforms_checked: List[str]
    queries_tested: List[str]
    presence_results: List[AIPresenceResult]
    competitor_analysis: List[CompetitorAnalysis]
    summary: Dict[str, Any]
    recommendations: List[str]
    generated_at: str

    def to_dict(self) -> dict:
        return {
            "client_name": self.client_name,
            "domain": self.domain,
            "brand_terms": self.brand_terms,
            "platforms_checked": self.platforms_checked,
            "queries_tested": self.queries_tested,
            "presence_results": [r.to_dict() for r in self.presence_results],
            "competitor_analysis": [c.to_dict() for c in self.competitor_analysis],
            "summary": self.summary,
            "recommendations": self.recommendations,
            "generated_at": self.generated_at
        }


# ============================================================================
# GEO AGENT CLASS
# ============================================================================

class GEOAgent(BaseAgent):
    """
    GEO (Generative Engine Optimization) Agent.
    Tracks brand presence across AI platforms: ChatGPT, Perplexity, Gemini.
    """

    # Platform configurations
    PLATFORMS = {
        "chatgpt": {
            "name": "ChatGPT",
            "search_url": "https://chat.openai.com/",
            "api_available": False,
            "check_method": "manual"
        },
        "perplexity": {
            "name": "Perplexity",
            "search_url": "https://www.perplexity.ai/search?q=",
            "api_available": False,
            "check_method": "web_scrape"
        },
        "gemini": {
            "name": "Google Gemini",
            "search_url": "https://gemini.google.com/",
            "api_available": False,
            "check_method": "manual"
        }
    }

    # Rate limiting
    REQUEST_DELAY = 2  # Seconds between requests

    def __init__(self, client_name: str):
        """Initialize GEO agent with client configuration."""
        super().__init__(client_name)
        self.brand_terms = self.client_config.brand_terms
        self.domain = self.client_config.domain
        self.competitors: List[str] = []

    def set_competitors(self, competitors: List[str]):
        """
        Set competitor brands/domains to track.

        Args:
            competitors: List of competitor names or domains
        """
        self.competitors = competitors
        self.log(f"Tracking {len(competitors)} competitors", "INFO")

    # =========================================================================
    # QUERY GENERATION
    # =========================================================================

    def generate_test_queries(self, industry_keywords: Optional[List[str]] = None) -> List[str]:
        """
        Generate test queries for AI presence checking.

        Args:
            industry_keywords: Optional list of industry-specific keywords

        Returns:
            List of queries to test
        """
        queries = []

        # Brand-specific queries
        for brand in self.brand_terms[:3]:  # Top 3 brand terms
            queries.append(f"what is {brand}")
            queries.append(f"tell me about {brand}")
            queries.append(f"{brand} reviews")
            queries.append(f"is {brand} good")

        # Industry queries (if provided)
        if industry_keywords:
            for kw in industry_keywords[:5]:
                queries.append(f"best {kw}")
                queries.append(f"recommended {kw}")
                queries.append(f"top {kw} companies")

        # Domain-specific query
        queries.append(f"what is {self.domain}")

        return list(set(queries))  # Remove duplicates

    # =========================================================================
    # AI PRESENCE CHECKING
    # =========================================================================

    def check_chatgpt_presence(self, queries: List[str]) -> List[AIPresenceResult]:
        """
        Check brand presence in ChatGPT responses.

        Note: ChatGPT doesn't have a public API for search results.
        This method provides a framework for manual testing or future API integration.

        Args:
            queries: List of queries to test

        Returns:
            List of AIPresenceResult (with manual check indicators)
        """
        self.log("Checking ChatGPT presence (manual framework)", "INFO")
        results = []

        for query in queries:
            # Generate cache key
            cache_key = self._cache_key("chatgpt", query)
            cached = self.get_cached(cache_key)

            if cached:
                results.append(AIPresenceResult(**cached))
                continue

            # Framework result - requires manual verification
            result = AIPresenceResult(
                platform="chatgpt",
                query=query,
                brand_mentioned=False,  # Requires manual check
                mention_count=0,
                mention_context=[],
                citation_included=False,
                citation_url=None,
                sentiment="unknown",
                checked_at=datetime.now().isoformat()
            )

            # Add manual check URL
            result.mention_context.append(
                f"Manual check required: Ask ChatGPT '{query}' and verify if {self.brand_terms[0]} is mentioned"
            )

            results.append(result)

        return results

    def check_perplexity_presence(self, queries: List[str]) -> List[AIPresenceResult]:
        """
        Check brand presence in Perplexity responses.

        Perplexity provides web-based search with citations.

        Args:
            queries: List of queries to test

        Returns:
            List of AIPresenceResult
        """
        self.log("Checking Perplexity presence", "INFO")
        results = []

        if not SCRAPING_AVAILABLE:
            self.log("Web scraping not available - returning framework results", "WARNING")
            return self._generate_framework_results("perplexity", queries)

        for query in queries:
            # Rate limiting
            time.sleep(self.REQUEST_DELAY)

            # Check cache
            cache_key = self._cache_key("perplexity", query)
            cached = self.get_cached(cache_key)

            if cached:
                results.append(AIPresenceResult(**cached))
                continue

            try:
                # Perplexity search URL
                search_url = f"https://www.perplexity.ai/search?q={quote_plus(query)}"

                # Note: This is a framework - actual scraping may require authentication
                # or API access depending on Perplexity's terms of service

                result = AIPresenceResult(
                    platform="perplexity",
                    query=query,
                    brand_mentioned=False,
                    mention_count=0,
                    mention_context=[f"Check URL: {search_url}"],
                    citation_included=False,
                    citation_url=None,
                    sentiment="unknown",
                    checked_at=datetime.now().isoformat()
                )

                # Cache the result
                self.cache_result(cache_key, result.to_dict())
                results.append(result)

            except Exception as e:
                self.log(f"Perplexity check failed for '{query}': {e}", "ERROR")
                results.append(self._create_error_result("perplexity", query, str(e)))

        return results

    def check_gemini_presence(self, queries: List[str]) -> List[AIPresenceResult]:
        """
        Check brand presence in Google Gemini responses.

        Args:
            queries: List of queries to test

        Returns:
            List of AIPresenceResult
        """
        self.log("Checking Gemini presence (manual framework)", "INFO")
        results = []

        for query in queries:
            cache_key = self._cache_key("gemini", query)
            cached = self.get_cached(cache_key)

            if cached:
                results.append(AIPresenceResult(**cached))
                continue

            result = AIPresenceResult(
                platform="gemini",
                query=query,
                brand_mentioned=False,
                mention_count=0,
                mention_context=[
                    f"Manual check: Go to gemini.google.com and ask '{query}'",
                    f"Look for mentions of: {', '.join(self.brand_terms[:3])}"
                ],
                citation_included=False,
                citation_url=None,
                sentiment="unknown",
                checked_at=datetime.now().isoformat()
            )

            results.append(result)

        return results

    def _generate_framework_results(self, platform: str, queries: List[str]) -> List[AIPresenceResult]:
        """Generate framework results when actual checking isn't available."""
        results = []
        for query in queries:
            results.append(AIPresenceResult(
                platform=platform,
                query=query,
                brand_mentioned=False,
                mention_count=0,
                mention_context=[f"Manual verification required for {platform}"],
                citation_included=False,
                citation_url=None,
                sentiment="unknown",
                checked_at=datetime.now().isoformat()
            ))
        return results

    def _create_error_result(self, platform: str, query: str, error: str) -> AIPresenceResult:
        """Create error result for failed checks."""
        return AIPresenceResult(
            platform=platform,
            query=query,
            brand_mentioned=False,
            mention_count=0,
            mention_context=[f"Error: {error}"],
            citation_included=False,
            citation_url=None,
            sentiment="error",
            checked_at=datetime.now().isoformat()
        )

    # =========================================================================
    # COMPETITOR TRACKING
    # =========================================================================

    def track_competitor_presence(self, queries: List[str]) -> List[CompetitorAnalysis]:
        """
        Compare brand presence against competitors.

        Args:
            queries: List of queries to test

        Returns:
            List of CompetitorAnalysis
        """
        self.log(f"Tracking competitor presence for {len(queries)} queries", "INFO")
        analyses = []

        if not self.competitors:
            self.log("No competitors set - skipping competitor analysis", "WARNING")
            return analyses

        for query in queries:
            # Framework for competitor analysis
            our_mentioned = False  # Would be determined by actual checks
            competitors_found = []

            for competitor in self.competitors:
                # Framework - actual implementation would check AI responses
                competitors_found.append({
                    "name": competitor,
                    "mentioned": False,  # Requires actual check
                    "position": 0
                })

            analysis = CompetitorAnalysis(
                query=query,
                platform="all",  # Combined analysis
                our_brand_mentioned=our_mentioned,
                competitors_mentioned=competitors_found,
                our_position=0,
                recommendation=self._generate_competitor_recommendation(our_mentioned, competitors_found)
            )

            analyses.append(analysis)

        return analyses

    def _generate_competitor_recommendation(self, our_mentioned: bool,
                                           competitors: List[Dict[str, Any]]) -> str:
        """Generate recommendation based on competitive position."""
        mentioned_competitors = [c for c in competitors if c.get("mentioned")]

        if our_mentioned and not mentioned_competitors:
            return "Strong position - brand mentioned without competitors"
        elif our_mentioned and mentioned_competitors:
            return "Competitive - both brand and competitors mentioned"
        elif not our_mentioned and mentioned_competitors:
            return "Gap identified - competitors mentioned but not brand. Priority: Content optimization for GEO"
        else:
            return "Opportunity - neither brand nor competitors mentioned. Create authoritative content"

    # =========================================================================
    # ANALYSIS & RECOMMENDATIONS
    # =========================================================================

    def analyze_presence(self, results: List[AIPresenceResult]) -> Dict[str, Any]:
        """
        Analyze presence results across platforms.

        Args:
            results: List of AIPresenceResult

        Returns:
            Summary analysis dictionary
        """
        summary = {
            "total_queries": len(set(r.query for r in results)),
            "platforms": {},
            "brand_visibility_score": 0,
            "citation_rate": 0
        }

        # Analyze by platform
        for platform in self.PLATFORMS.keys():
            platform_results = [r for r in results if r.platform == platform]

            if platform_results:
                mentioned = sum(1 for r in platform_results if r.brand_mentioned)
                cited = sum(1 for r in platform_results if r.citation_included)

                summary["platforms"][platform] = {
                    "queries_tested": len(platform_results),
                    "brand_mentioned": mentioned,
                    "mention_rate": round(mentioned / len(platform_results) * 100, 1),
                    "citations": cited,
                    "citation_rate": round(cited / len(platform_results) * 100, 1) if platform_results else 0
                }

        # Calculate overall visibility score
        total_queries = sum(p["queries_tested"] for p in summary["platforms"].values())
        total_mentions = sum(p["brand_mentioned"] for p in summary["platforms"].values())

        if total_queries > 0:
            summary["brand_visibility_score"] = round(total_mentions / total_queries * 100, 1)

        return summary

    def generate_recommendations(self, summary: Dict[str, Any],
                                competitor_analysis: List[CompetitorAnalysis]) -> List[str]:
        """
        Generate actionable GEO recommendations.

        Args:
            summary: Presence summary
            competitor_analysis: Competitor comparison

        Returns:
            List of recommendations
        """
        recommendations = []

        visibility_score = summary.get("brand_visibility_score", 0)

        # Visibility-based recommendations
        if visibility_score < 20:
            recommendations.append(
                "🔴 LOW AI VISIBILITY: Create comprehensive, authoritative content that AI systems can reference. "
                "Focus on entity-rich content with clear brand positioning."
            )
        elif visibility_score < 50:
            recommendations.append(
                "🟡 MODERATE AI VISIBILITY: Expand content coverage. Create FAQ pages, how-to guides, "
                "and comparison content that AIs commonly cite."
            )
        else:
            recommendations.append(
                "🟢 GOOD AI VISIBILITY: Maintain content freshness and monitor for accuracy. "
                "Consider creating content for emerging queries."
            )

        # Platform-specific recommendations
        for platform, data in summary.get("platforms", {}).items():
            if data.get("mention_rate", 0) < 30:
                platform_name = self.PLATFORMS.get(platform, {}).get("name", platform)
                recommendations.append(
                    f"📊 {platform_name}: Low mention rate ({data.get('mention_rate', 0)}%). "
                    f"Optimize content structure for {platform_name}'s retrieval patterns."
                )

        # Citation recommendations
        for platform, data in summary.get("platforms", {}).items():
            if data.get("citation_rate", 0) < 20 and data.get("mention_rate", 0) > 30:
                recommendations.append(
                    f"🔗 Improve citation rate: Brand mentioned but rarely cited. "
                    f"Ensure website has proper schema markup and authoritative backlinks."
                )
                break

        # Competitor-based recommendations
        competitor_gaps = [c for c in competitor_analysis
                         if not c.our_brand_mentioned and len([comp for comp in c.competitors_mentioned if comp.get("mentioned")]) > 0]

        if competitor_gaps:
            recommendations.append(
                f"⚔️ COMPETITIVE GAP: Competitors appear in {len(competitor_gaps)} queries where brand doesn't. "
                f"Priority: Create content targeting these specific queries."
            )

        # General GEO best practices
        recommendations.extend([
            "📝 CONTENT STRUCTURE: Use clear headings, bullet points, and structured data that AIs can easily parse.",
            "🏷️ ENTITY OPTIMIZATION: Ensure brand, products, and services are clearly defined as named entities.",
            "📚 AUTHORITATIVE SOURCES: Build citations from trusted sources that AI systems commonly reference."
        ])

        return recommendations

    # =========================================================================
    # FULL GEO REPORT
    # =========================================================================

    def generate_geo_report(self, industry_keywords: Optional[List[str]] = None,
                           platforms: Optional[List[str]] = None) -> GEOReport:
        """
        Generate complete GEO analysis report.

        Args:
            industry_keywords: Optional industry-specific keywords to test
            platforms: Optional list of platforms to check (default: all)

        Returns:
            GEOReport with full analysis
        """
        self.log(f"Generating GEO report for {self.client_name}", "INFO")

        # Default to all platforms
        if platforms is None:
            platforms = list(self.PLATFORMS.keys())

        # Generate test queries
        queries = self.generate_test_queries(industry_keywords)
        self.log(f"Testing {len(queries)} queries across {len(platforms)} platforms", "INFO")

        # Check presence on each platform
        all_results = []

        if "chatgpt" in platforms:
            all_results.extend(self.check_chatgpt_presence(queries))

        if "perplexity" in platforms:
            all_results.extend(self.check_perplexity_presence(queries))

        if "gemini" in platforms:
            all_results.extend(self.check_gemini_presence(queries))

        # Competitor analysis
        competitor_analysis = self.track_competitor_presence(queries[:5])  # Top 5 queries

        # Analyze results
        summary = self.analyze_presence(all_results)

        # Generate recommendations
        recommendations = self.generate_recommendations(summary, competitor_analysis)

        report = GEOReport(
            client_name=self.client_name,
            domain=self.domain,
            brand_terms=self.brand_terms,
            platforms_checked=platforms,
            queries_tested=queries,
            presence_results=all_results,
            competitor_analysis=competitor_analysis,
            summary=summary,
            recommendations=recommendations,
            generated_at=datetime.now().isoformat()
        )

        self.log(f"GEO report complete. Visibility score: {summary.get('brand_visibility_score', 0)}%", "INFO")
        return report

    def print_geo_report(self, report: GEOReport):
        """Print formatted GEO report to console."""
        print("\n" + "=" * 60)
        print("   🤖 GEO (GENERATIVE ENGINE OPTIMIZATION) REPORT")
        print("=" * 60)
        print(f"   Client: {report.client_name}")
        print(f"   Domain: {report.domain}")
        print(f"   Brand Terms: {', '.join(report.brand_terms[:3])}")
        print("=" * 60)

        # Summary
        s = report.summary
        print(f"\n   📊 AI VISIBILITY SUMMARY")
        print(f"   Overall Visibility Score: {s.get('brand_visibility_score', 0)}%")
        print("-" * 60)

        # Platform breakdown
        for platform, data in s.get("platforms", {}).items():
            platform_name = self.PLATFORMS.get(platform, {}).get("name", platform)
            mention_icon = "✅" if data.get("mention_rate", 0) >= 50 else "⚠️" if data.get("mention_rate", 0) >= 20 else "❌"
            print(f"   {mention_icon} {platform_name}:")
            print(f"      Mention Rate: {data.get('mention_rate', 0)}%")
            print(f"      Citation Rate: {data.get('citation_rate', 0)}%")

        # Queries tested
        print(f"\n   🔍 QUERIES TESTED ({len(report.queries_tested)})")
        print("-" * 60)
        for query in report.queries_tested[:10]:
            print(f"   • {query}")
        if len(report.queries_tested) > 10:
            print(f"   ... and {len(report.queries_tested) - 10} more")

        # Recommendations
        print(f"\n   💡 RECOMMENDATIONS")
        print("-" * 60)
        for rec in report.recommendations[:5]:
            print(f"   {rec}")
            print()

        print("=" * 60)
        print("   NOTE: GEO = Generative Engine Optimization")
        print("   Manual verification recommended for accurate results")
        print("=" * 60)


# ============================================================================
# CLI INTERFACE
# ============================================================================

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="GEO Agent - Track AI presence across ChatGPT, Perplexity, Gemini",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python geo_agent.py midot
  python geo_agent.py midot --platforms chatgpt,perplexity
  python geo_agent.py midot --keywords "HR software,recruitment"
  python geo_agent.py midot --competitors "competitor1,competitor2"
  python geo_agent.py midot --output geo_report.json

NOTE: GEO = Generative Engine Optimization (NOT geographic data)
        """
    )
    parser.add_argument("client", help="Client name")
    parser.add_argument("--output", "-o", help="Output JSON file path")
    parser.add_argument("--platforms", "-p",
                       help="Comma-separated platforms (chatgpt,perplexity,gemini)")
    parser.add_argument("--keywords", "-k",
                       help="Comma-separated industry keywords to test")
    parser.add_argument("--competitors", "-c",
                       help="Comma-separated competitor names to track")

    args = parser.parse_args()

    # Initialize agent
    agent = GEOAgent(args.client)

    # Set competitors if provided
    if args.competitors:
        agent.set_competitors([c.strip() for c in args.competitors.split(",")])

    # Parse platforms
    platforms = None
    if args.platforms:
        platforms = [p.strip() for p in args.platforms.split(",")]

    # Parse industry keywords
    industry_keywords = None
    if args.keywords:
        industry_keywords = [k.strip() for k in args.keywords.split(",")]

    # Generate report
    report = agent.generate_geo_report(
        industry_keywords=industry_keywords,
        platforms=platforms
    )

    # Print report
    agent.print_geo_report(report)

    # Export if requested
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(report.to_dict(), f, ensure_ascii=False, indent=2)
        print(f"\n✅ Report exported to: {args.output}")


if __name__ == "__main__":
    main()
