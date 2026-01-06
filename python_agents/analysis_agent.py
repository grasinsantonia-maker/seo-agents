#!/usr/bin/env python3
"""
ANALYSIS AGENT - Analyze trends, identify opportunities, detect issues
======================================================================
Performs deep analysis on SEO data to surface actionable insights.

Author: Nadav Digital
Version: 1.0.0
"""

import sys
import json
import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from collections import defaultdict

# Add parent directory for imports
sys.path.insert(0, '/Users/antoniasepulvedagrasins')

from SEO_PROTOCOLS.agents.base_agent import BaseAgent
from SEO_PROTOCOLS.agents.data_agent import DataAgent, UnifiedReport, GSCData, GA4Data, SERankingData


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class Trend:
    """Trend analysis result"""
    metric: str
    direction: str  # up, down, stable
    change_percent: float
    current_value: float
    previous_value: float
    period: str
    significance: str  # high, medium, low

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Opportunity:
    """SEO opportunity"""
    type: str  # quick_win, content_gap, ctr_improvement, etc.
    keyword: Optional[str]
    page: Optional[str]
    current_position: Optional[float]
    potential_impact: str  # high, medium, low
    description: str
    action: str
    estimated_clicks: Optional[int] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Issue:
    """SEO issue/problem"""
    type: str  # position_drop, traffic_anomaly, ctr_issue, etc.
    severity: str  # critical, warning, info
    keyword: Optional[str]
    page: Optional[str]
    description: str
    impact: str
    recommendation: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Insight:
    """Actionable insight"""
    category: str  # performance, content, technical, competitive
    title: str
    description: str
    priority: str  # high, medium, low
    data_points: Dict[str, Any]

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class AnalysisReport:
    """Complete analysis report"""
    client_name: str
    date_range: Dict[str, str]
    trends: List[Trend]
    opportunities: List[Opportunity]
    issues: List[Issue]
    insights: List[Insight]
    summary: Dict[str, Any]
    analyzed_at: str

    def to_dict(self) -> dict:
        return {
            "client_name": self.client_name,
            "date_range": self.date_range,
            "trends": [t.to_dict() for t in self.trends],
            "opportunities": [o.to_dict() for o in self.opportunities],
            "issues": [i.to_dict() for i in self.issues],
            "insights": [i.to_dict() for i in self.insights],
            "summary": self.summary,
            "analyzed_at": self.analyzed_at
        }


# ============================================================================
# ANALYSIS AGENT CLASS
# ============================================================================

class AnalysisAgent(BaseAgent):
    """
    Analysis agent for identifying trends, opportunities, and issues.
    Performs deep analysis on SEO data to surface actionable insights.
    """

    # Analysis thresholds
    SIGNIFICANT_CHANGE_THRESHOLD = 10  # 10% change is significant
    QUICK_WIN_POSITION_RANGE = (4, 20)  # Positions 4-20 are quick wins
    LOW_CTR_THRESHOLD = 0.02  # 2% CTR is low for high positions
    POSITION_DROP_THRESHOLD = 5  # 5+ position drop is concerning
    TRAFFIC_ANOMALY_THRESHOLD = 0.30  # 30% traffic change is anomaly

    def __init__(self, client_name: str):
        """Initialize analysis agent."""
        super().__init__(client_name)
        self.data_agent = DataAgent(client_name)

    # =========================================================================
    # TREND ANALYSIS
    # =========================================================================

    def analyze_trends(self, current_data: UnifiedReport,
                      previous_data: Optional[UnifiedReport] = None) -> List[Trend]:
        """
        Analyze trends comparing current vs previous period.

        Args:
            current_data: Current period data
            previous_data: Previous period data (optional)

        Returns:
            List of Trend objects
        """
        self.log("Analyzing trends", "INFO")
        trends = []

        # If no previous data, analyze internal trends
        if not previous_data:
            trends.extend(self._analyze_internal_trends(current_data))
            return trends

        # Compare GSC metrics
        if current_data.gsc_data and previous_data.gsc_data:
            trends.extend(self._compare_gsc_metrics(
                current_data.gsc_data,
                previous_data.gsc_data
            ))

        # Compare GA4 metrics
        if current_data.ga4_data and previous_data.ga4_data:
            trends.extend(self._compare_ga4_metrics(
                current_data.ga4_data,
                previous_data.ga4_data
            ))

        # Compare SE Ranking metrics
        if current_data.se_ranking_data and previous_data.se_ranking_data:
            trends.extend(self._compare_se_ranking_metrics(
                current_data.se_ranking_data,
                previous_data.se_ranking_data
            ))

        return trends

    def _analyze_internal_trends(self, data: UnifiedReport) -> List[Trend]:
        """Analyze trends within current data (no comparison period)."""
        trends = []

        if data.se_ranking_data:
            se = data.se_ranking_data

            # Position movement trends
            up = se.movement.get('up', 0)
            down = se.movement.get('down', 0)
            total = up + down + se.movement.get('stable', 0)

            if total > 0:
                up_pct = (up / total) * 100
                direction = "up" if up > down else "down" if down > up else "stable"

                trends.append(Trend(
                    metric="Keyword Movement",
                    direction=direction,
                    change_percent=round(up_pct if direction == "up" else (down / total) * 100, 1),
                    current_value=up if direction == "up" else down,
                    previous_value=total - (up if direction == "up" else down),
                    period="current",
                    significance="high" if abs(up - down) > total * 0.2 else "medium"
                ))

        return trends

    def _compare_gsc_metrics(self, current: GSCData, previous: GSCData) -> List[Trend]:
        """Compare GSC metrics between periods."""
        trends = []
        period = f"{current.date_range['start']} vs {previous.date_range['start']}"

        # Clicks trend
        if previous.total_clicks > 0:
            clicks_change = ((current.total_clicks - previous.total_clicks) / previous.total_clicks) * 100
            trends.append(Trend(
                metric="GSC Clicks",
                direction="up" if clicks_change > 0 else "down" if clicks_change < 0 else "stable",
                change_percent=round(abs(clicks_change), 1),
                current_value=current.total_clicks,
                previous_value=previous.total_clicks,
                period=period,
                significance="high" if abs(clicks_change) > self.SIGNIFICANT_CHANGE_THRESHOLD else "medium"
            ))

        # Impressions trend
        if previous.total_impressions > 0:
            imp_change = ((current.total_impressions - previous.total_impressions) / previous.total_impressions) * 100
            trends.append(Trend(
                metric="GSC Impressions",
                direction="up" if imp_change > 0 else "down" if imp_change < 0 else "stable",
                change_percent=round(abs(imp_change), 1),
                current_value=current.total_impressions,
                previous_value=previous.total_impressions,
                period=period,
                significance="high" if abs(imp_change) > self.SIGNIFICANT_CHANGE_THRESHOLD else "medium"
            ))

        # Position trend (lower is better)
        if previous.average_position > 0:
            pos_change = previous.average_position - current.average_position  # Positive = improvement
            trends.append(Trend(
                metric="Average Position",
                direction="up" if pos_change > 0 else "down" if pos_change < 0 else "stable",
                change_percent=round(abs(pos_change), 1),
                current_value=current.average_position,
                previous_value=previous.average_position,
                period=period,
                significance="high" if abs(pos_change) > 2 else "medium" if abs(pos_change) > 0.5 else "low"
            ))

        return trends

    def _compare_ga4_metrics(self, current: GA4Data, previous: GA4Data) -> List[Trend]:
        """Compare GA4 metrics between periods."""
        trends = []
        period = f"{current.date_range['start']} vs {previous.date_range['start']}"

        # Organic users trend
        if previous.organic_users > 0:
            users_change = ((current.organic_users - previous.organic_users) / previous.organic_users) * 100
            trends.append(Trend(
                metric="Organic Users",
                direction="up" if users_change > 0 else "down" if users_change < 0 else "stable",
                change_percent=round(abs(users_change), 1),
                current_value=current.organic_users,
                previous_value=previous.organic_users,
                period=period,
                significance="high" if abs(users_change) > self.SIGNIFICANT_CHANGE_THRESHOLD else "medium"
            ))

        # Organic percentage trend
        if previous.organic_percentage > 0:
            org_pct_change = current.organic_percentage - previous.organic_percentage
            trends.append(Trend(
                metric="Organic Traffic Share",
                direction="up" if org_pct_change > 0 else "down" if org_pct_change < 0 else "stable",
                change_percent=round(abs(org_pct_change), 1),
                current_value=current.organic_percentage,
                previous_value=previous.organic_percentage,
                period=period,
                significance="medium"
            ))

        return trends

    def _compare_se_ranking_metrics(self, current: SERankingData, previous: SERankingData) -> List[Trend]:
        """Compare SE Ranking metrics between periods."""
        trends = []

        # Visibility trend
        if previous.visibility_percent > 0:
            vis_change = ((current.visibility_percent - previous.visibility_percent) / previous.visibility_percent) * 100
            trends.append(Trend(
                metric="SE Ranking Visibility",
                direction="up" if vis_change > 0 else "down" if vis_change < 0 else "stable",
                change_percent=round(abs(vis_change), 1),
                current_value=current.visibility_percent,
                previous_value=previous.visibility_percent,
                period="current vs previous",
                significance="high" if abs(vis_change) > self.SIGNIFICANT_CHANGE_THRESHOLD else "medium"
            ))

        # Top 10 keywords trend
        current_top10 = current.positions.get('top10', 0)
        previous_top10 = previous.positions.get('top10', 0)
        if previous_top10 > 0:
            top10_change = ((current_top10 - previous_top10) / previous_top10) * 100
            trends.append(Trend(
                metric="Keywords in Top 10",
                direction="up" if top10_change > 0 else "down" if top10_change < 0 else "stable",
                change_percent=round(abs(top10_change), 1),
                current_value=current_top10,
                previous_value=previous_top10,
                period="current vs previous",
                significance="high" if abs(top10_change) > 20 else "medium"
            ))

        return trends

    # =========================================================================
    # OPPORTUNITY IDENTIFICATION
    # =========================================================================

    def identify_opportunities(self, data: UnifiedReport) -> List[Opportunity]:
        """
        Identify SEO opportunities from the data.

        Args:
            data: UnifiedReport with all data

        Returns:
            List of Opportunity objects sorted by potential impact
        """
        self.log("Identifying opportunities", "INFO")
        opportunities = []

        # Quick wins (positions 4-20)
        opportunities.extend(self._find_quick_wins(data))

        # High impression, low CTR opportunities
        opportunities.extend(self._find_ctr_opportunities(data))

        # Content gaps
        opportunities.extend(self._find_content_gaps(data))

        # Sort by potential impact
        impact_order = {"high": 0, "medium": 1, "low": 2}
        opportunities.sort(key=lambda x: impact_order.get(x.potential_impact, 3))

        return opportunities

    def _find_quick_wins(self, data: UnifiedReport) -> List[Opportunity]:
        """Find keywords in positions 4-20 (quick wins)."""
        opportunities = []

        if data.gsc_data:
            for query in data.gsc_data.queries:
                position = query.get('position', 0)
                if self.QUICK_WIN_POSITION_RANGE[0] <= position <= self.QUICK_WIN_POSITION_RANGE[1]:
                    impressions = query.get('impressions', 0)
                    clicks = query.get('clicks', 0)

                    # Estimate potential clicks if moved to top 3
                    # Assumption: Top 3 gets ~30% CTR
                    potential_clicks = int(impressions * 0.30) - clicks

                    if potential_clicks > 10:  # Only significant opportunities
                        impact = "high" if potential_clicks > 100 else "medium" if potential_clicks > 30 else "low"

                        opportunities.append(Opportunity(
                            type="quick_win",
                            keyword=query.get('query'),
                            page=None,
                            current_position=position,
                            potential_impact=impact,
                            description=f"'{query.get('query')}' is at position {position:.0f} with {impressions:,} impressions",
                            action="Optimize content and build links to move to top 3",
                            estimated_clicks=potential_clicks
                        ))

        # Also check SE Ranking keywords
        if data.se_ranking_data:
            for kw in data.se_ranking_data.keywords:
                position = kw.get('position', 0)
                if self.QUICK_WIN_POSITION_RANGE[0] <= position <= self.QUICK_WIN_POSITION_RANGE[1]:
                    volume = kw.get('volume', 0)

                    if volume > 100:  # Only keywords with decent volume
                        impact = "high" if volume > 1000 else "medium" if volume > 300 else "low"

                        opportunities.append(Opportunity(
                            type="quick_win",
                            keyword=kw.get('name'),
                            page=kw.get('landing_page'),
                            current_position=position,
                            potential_impact=impact,
                            description=f"'{kw.get('name')}' position {position} with {volume:,} monthly volume",
                            action="Improve on-page SEO and content depth",
                            estimated_clicks=int(volume * 0.20)  # Estimated 20% CTR in top 3
                        ))

        return opportunities[:15]  # Top 15 quick wins

    def _find_ctr_opportunities(self, data: UnifiedReport) -> List[Opportunity]:
        """Find high-impression, low-CTR keywords."""
        opportunities = []

        if not data.gsc_data:
            return opportunities

        # Expected CTR by position (approximation)
        expected_ctr = {
            1: 0.30, 2: 0.15, 3: 0.10, 4: 0.07, 5: 0.05,
            6: 0.04, 7: 0.03, 8: 0.03, 9: 0.02, 10: 0.02
        }

        for query in data.gsc_data.queries:
            position = query.get('position', 0)
            actual_ctr = query.get('ctr', 0) / 100  # Convert from percentage
            impressions = query.get('impressions', 0)

            if position <= 10 and impressions > 100:
                expected = expected_ctr.get(int(position), 0.02)

                if actual_ctr < expected * 0.5:  # CTR is less than 50% of expected
                    potential_clicks = int(impressions * (expected - actual_ctr))

                    opportunities.append(Opportunity(
                        type="ctr_improvement",
                        keyword=query.get('query'),
                        page=None,
                        current_position=position,
                        potential_impact="high" if potential_clicks > 50 else "medium",
                        description=f"'{query.get('query')}' has {actual_ctr*100:.1f}% CTR (expected {expected*100:.0f}% for position {position:.0f})",
                        action="Improve title tag and meta description for better click appeal",
                        estimated_clicks=potential_clicks
                    ))

        return opportunities[:10]  # Top 10 CTR opportunities

    def _find_content_gaps(self, data: UnifiedReport) -> List[Opportunity]:
        """Find content gap opportunities."""
        opportunities = []

        if not data.se_ranking_data:
            return opportunities

        # Find keywords with no landing page or poor landing page
        for kw in data.se_ranking_data.keywords:
            landing_page = kw.get('landing_page', '')
            position = kw.get('position', 0)
            volume = kw.get('volume', 0)

            # No dedicated landing page
            if not landing_page or landing_page.endswith('/'):
                if volume > 200 and position > 10:
                    opportunities.append(Opportunity(
                        type="content_gap",
                        keyword=kw.get('name'),
                        page=landing_page,
                        current_position=position if position > 0 else None,
                        potential_impact="high" if volume > 500 else "medium",
                        description=f"'{kw.get('name')}' ({volume:,} volume) has no dedicated content",
                        action="Create dedicated landing page targeting this keyword",
                        estimated_clicks=int(volume * 0.15)
                    ))

        return opportunities[:10]

    # =========================================================================
    # ISSUE DETECTION
    # =========================================================================

    def detect_issues(self, data: UnifiedReport,
                     previous_data: Optional[UnifiedReport] = None) -> List[Issue]:
        """
        Detect SEO issues and problems.

        Args:
            data: Current period data
            previous_data: Previous period data for comparison

        Returns:
            List of Issue objects sorted by severity
        """
        self.log("Detecting issues", "INFO")
        issues = []

        # Position drops
        issues.extend(self._detect_position_drops(data, previous_data))

        # Traffic anomalies
        issues.extend(self._detect_traffic_anomalies(data, previous_data))

        # CTR issues
        issues.extend(self._detect_ctr_issues(data))

        # Lost keywords
        issues.extend(self._detect_lost_keywords(data))

        # Sort by severity
        severity_order = {"critical": 0, "warning": 1, "info": 2}
        issues.sort(key=lambda x: severity_order.get(x.severity, 3))

        return issues

    def _detect_position_drops(self, data: UnifiedReport,
                               previous_data: Optional[UnifiedReport]) -> List[Issue]:
        """Detect significant position drops."""
        issues = []

        if not data.se_ranking_data:
            return issues

        for kw in data.se_ranking_data.keywords:
            current_pos = kw.get('position', 0)
            prev_pos = kw.get('previous_position', current_pos)

            if prev_pos > 0 and current_pos > 0:
                drop = current_pos - prev_pos

                if drop >= self.POSITION_DROP_THRESHOLD:
                    volume = kw.get('volume', 0)
                    severity = "critical" if drop >= 10 and volume > 500 else "warning"

                    issues.append(Issue(
                        type="position_drop",
                        severity=severity,
                        keyword=kw.get('name'),
                        page=kw.get('landing_page'),
                        description=f"'{kw.get('name')}' dropped {drop} positions ({prev_pos} → {current_pos})",
                        impact=f"Potential loss of {int(volume * 0.1):,} clicks/month" if volume else "Unknown impact",
                        recommendation="Review content freshness, check for technical issues, analyze competitor changes"
                    ))

        return issues[:10]

    def _detect_traffic_anomalies(self, data: UnifiedReport,
                                  previous_data: Optional[UnifiedReport]) -> List[Issue]:
        """Detect unusual traffic changes."""
        issues = []

        if not previous_data:
            return issues

        # GSC traffic anomaly
        if data.gsc_data and previous_data.gsc_data:
            current_clicks = data.gsc_data.total_clicks
            prev_clicks = previous_data.gsc_data.total_clicks

            if prev_clicks > 0:
                change = (current_clicks - prev_clicks) / prev_clicks

                if abs(change) >= self.TRAFFIC_ANOMALY_THRESHOLD:
                    severity = "critical" if change < -0.5 else "warning"
                    direction = "decrease" if change < 0 else "increase"

                    issues.append(Issue(
                        type="traffic_anomaly",
                        severity=severity,
                        keyword=None,
                        page=None,
                        description=f"GSC clicks {direction}d by {abs(change)*100:.0f}% ({prev_clicks:,} → {current_clicks:,})",
                        impact=f"{'Loss' if change < 0 else 'Gain'} of {abs(current_clicks - prev_clicks):,} clicks",
                        recommendation="Investigate algorithm updates, technical issues, or seasonal patterns"
                    ))

        return issues

    def _detect_ctr_issues(self, data: UnifiedReport) -> List[Issue]:
        """Detect abnormally low CTR for high-position keywords."""
        issues = []

        if not data.gsc_data:
            return issues

        for query in data.gsc_data.queries[:100]:  # Check top 100 queries
            position = query.get('position', 0)
            ctr = query.get('ctr', 0) / 100
            impressions = query.get('impressions', 0)

            # Top 5 positions with very low CTR
            if position <= 5 and ctr < self.LOW_CTR_THRESHOLD and impressions > 500:
                issues.append(Issue(
                    type="ctr_issue",
                    severity="warning",
                    keyword=query.get('query'),
                    page=None,
                    description=f"'{query.get('query')}' at position {position:.0f} has only {ctr*100:.1f}% CTR",
                    impact=f"Missing potential clicks from {impressions:,} impressions",
                    recommendation="Improve title tag and meta description to increase click appeal"
                ))

        return issues[:5]

    def _detect_lost_keywords(self, data: UnifiedReport) -> List[Issue]:
        """Detect keywords lost from top 10."""
        issues = []

        if not data.se_ranking_data:
            return issues

        for kw in data.se_ranking_data.keywords:
            current_pos = kw.get('position', 0)
            prev_pos = kw.get('previous_position', 0)
            volume = kw.get('volume', 0)

            # Was in top 10, now not
            if prev_pos > 0 and prev_pos <= 10 and current_pos > 10:
                severity = "critical" if volume > 500 else "warning"

                issues.append(Issue(
                    type="lost_keyword",
                    severity=severity,
                    keyword=kw.get('name'),
                    page=kw.get('landing_page'),
                    description=f"'{kw.get('name')}' fell out of top 10 ({prev_pos} → {current_pos})",
                    impact=f"Lost visibility for {volume:,} monthly searches",
                    recommendation="Urgent content refresh and link building needed"
                ))

        return issues[:5]

    # =========================================================================
    # INSIGHT GENERATION
    # =========================================================================

    def generate_insights(self, data: UnifiedReport,
                         trends: List[Trend],
                         opportunities: List[Opportunity],
                         issues: List[Issue]) -> List[Insight]:
        """
        Generate actionable insights from analysis.

        Args:
            data: UnifiedReport
            trends: Analyzed trends
            opportunities: Identified opportunities
            issues: Detected issues

        Returns:
            List of Insight objects
        """
        self.log("Generating insights", "INFO")
        insights = []

        # Performance insight
        if data.gsc_data:
            gsc = data.gsc_data
            insights.append(Insight(
                category="performance",
                title="Organic Search Performance",
                description=f"Generated {gsc.total_clicks:,} clicks from {gsc.total_impressions:,} impressions ({gsc.average_ctr}% CTR) at average position {gsc.average_position:.1f}",
                priority="high",
                data_points={
                    "clicks": gsc.total_clicks,
                    "impressions": gsc.total_impressions,
                    "ctr": gsc.average_ctr,
                    "position": gsc.average_position
                }
            ))

        # Brand vs non-brand insight
        if data.gsc_data and data.gsc_data.brand_percentage > 0:
            brand_pct = data.gsc_data.brand_percentage
            priority = "high" if brand_pct > 70 else "medium"

            if brand_pct > 50:
                description = f"Brand searches dominate ({brand_pct}%). Focus on growing non-brand traffic."
            else:
                description = f"Good non-brand presence ({100-brand_pct:.0f}%). Continue content expansion."

            insights.append(Insight(
                category="content",
                title="Brand vs Non-Brand Balance",
                description=description,
                priority=priority,
                data_points={
                    "brand_percentage": brand_pct,
                    "brand_clicks": data.gsc_data.brand_clicks
                }
            ))

        # Quick wins insight
        quick_wins = [o for o in opportunities if o.type == "quick_win"]
        if quick_wins:
            total_potential = sum(o.estimated_clicks or 0 for o in quick_wins)
            insights.append(Insight(
                category="content",
                title="Quick Win Opportunities",
                description=f"Found {len(quick_wins)} keywords in positions 4-20 with potential for {total_potential:,} additional clicks/month",
                priority="high" if total_potential > 500 else "medium",
                data_points={
                    "count": len(quick_wins),
                    "potential_clicks": total_potential,
                    "top_keywords": [o.keyword for o in quick_wins[:5]]
                }
            ))

        # Issues insight
        critical_issues = [i for i in issues if i.severity == "critical"]
        if critical_issues:
            insights.append(Insight(
                category="technical",
                title="Critical Issues Requiring Attention",
                description=f"{len(critical_issues)} critical issues detected that may significantly impact traffic",
                priority="high",
                data_points={
                    "count": len(critical_issues),
                    "types": list(set(i.type for i in critical_issues))
                }
            ))

        # Visibility insight
        if data.se_ranking_data:
            se = data.se_ranking_data
            insights.append(Insight(
                category="competitive",
                title="Search Visibility Status",
                description=f"Visibility: {se.visibility_percent}% | Top 10: {se.positions.get('top10', 0)} keywords | Movement: {se.movement.get('up', 0)} ↑ {se.movement.get('down', 0)} ↓",
                priority="medium",
                data_points={
                    "visibility": se.visibility_percent,
                    "top10": se.positions.get('top10', 0),
                    "movement_up": se.movement.get('up', 0),
                    "movement_down": se.movement.get('down', 0)
                }
            ))

        return insights

    # =========================================================================
    # FULL ANALYSIS REPORT
    # =========================================================================

    def get_full_analysis(self, start_date: str, end_date: str,
                         compare_previous: bool = False) -> AnalysisReport:
        """
        Generate complete analysis report.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            compare_previous: Whether to fetch and compare previous period

        Returns:
            AnalysisReport with all analysis
        """
        self.log(f"Starting full analysis: {start_date} to {end_date}", "INFO")

        # Fetch current data
        current_data = self.data_agent.fetch_all(start_date, end_date)

        # Optionally fetch previous period
        previous_data = None
        if compare_previous:
            # Calculate previous period (same duration)
            from datetime import datetime
            start = datetime.strptime(start_date, "%Y-%m-%d")
            end = datetime.strptime(end_date, "%Y-%m-%d")
            duration = (end - start).days

            prev_end = start - timedelta(days=1)
            prev_start = prev_end - timedelta(days=duration)

            previous_data = self.data_agent.fetch_all(
                prev_start.strftime("%Y-%m-%d"),
                prev_end.strftime("%Y-%m-%d")
            )

        # Run all analyses
        trends = self.analyze_trends(current_data, previous_data)
        opportunities = self.identify_opportunities(current_data)
        issues = self.detect_issues(current_data, previous_data)
        insights = self.generate_insights(current_data, trends, opportunities, issues)

        # Create summary
        summary = {
            "total_trends": len(trends),
            "positive_trends": len([t for t in trends if t.direction == "up"]),
            "negative_trends": len([t for t in trends if t.direction == "down"]),
            "total_opportunities": len(opportunities),
            "high_impact_opportunities": len([o for o in opportunities if o.potential_impact == "high"]),
            "total_issues": len(issues),
            "critical_issues": len([i for i in issues if i.severity == "critical"]),
            "total_insights": len(insights)
        }

        report = AnalysisReport(
            client_name=self.client_name,
            date_range={'start': start_date, 'end': end_date},
            trends=trends,
            opportunities=opportunities,
            issues=issues,
            insights=insights,
            summary=summary,
            analyzed_at=datetime.now().isoformat()
        )

        self.log(f"Analysis complete. {len(opportunities)} opportunities, {len(issues)} issues", "INFO")
        return report

    def print_analysis_report(self, report: AnalysisReport):
        """Print formatted analysis report to console."""
        print("\n" + "=" * 60)
        print("   📈 ANALYSIS REPORT")
        print("=" * 60)
        print(f"   Client: {report.client_name}")
        print(f"   Period: {report.date_range['start']} to {report.date_range['end']}")
        print("=" * 60)

        # Summary
        s = report.summary
        print(f"\n   📊 SUMMARY")
        print(f"   Trends: {s['positive_trends']} ↑ | {s['negative_trends']} ↓")
        print(f"   Opportunities: {s['high_impact_opportunities']} high impact / {s['total_opportunities']} total")
        print(f"   Issues: {s['critical_issues']} critical / {s['total_issues']} total")

        # Key Insights
        print(f"\n   💡 KEY INSIGHTS")
        print("-" * 60)
        for insight in report.insights[:5]:
            priority_icon = "🔴" if insight.priority == "high" else "🟡" if insight.priority == "medium" else "🟢"
            print(f"   {priority_icon} {insight.title}")
            print(f"      {insight.description}")

        # Top Opportunities
        print(f"\n   🎯 TOP OPPORTUNITIES")
        print("-" * 60)
        for opp in report.opportunities[:5]:
            impact_icon = "🔴" if opp.potential_impact == "high" else "🟡"
            print(f"   {impact_icon} [{opp.type}] {opp.description}")
            if opp.estimated_clicks:
                print(f"      Potential: +{opp.estimated_clicks:,} clicks")

        # Critical Issues
        if report.issues:
            print(f"\n   ⚠️ ISSUES")
            print("-" * 60)
            for issue in report.issues[:5]:
                severity_icon = "🔴" if issue.severity == "critical" else "🟡" if issue.severity == "warning" else "🟢"
                print(f"   {severity_icon} [{issue.type}] {issue.description}")

        print("\n" + "=" * 60)


# ============================================================================
# CLI INTERFACE
# ============================================================================

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="SEO Analysis Agent - Identify trends, opportunities, and issues",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python analysis_agent.py midot 2025-12-01 2025-12-31
  python analysis_agent.py midot 2025-12-01 2025-12-31 --compare-previous
  python analysis_agent.py midot 2025-12-01 2025-12-31 --opportunities
  python analysis_agent.py midot 2025-12-01 2025-12-31 --output report.json
        """
    )
    parser.add_argument("client", help="Client name")
    parser.add_argument("start_date", help="Start date (YYYY-MM-DD)")
    parser.add_argument("end_date", help="End date (YYYY-MM-DD)")
    parser.add_argument("--output", "-o", help="Output JSON file path")
    parser.add_argument("--compare-previous", action="store_true",
                       help="Compare with previous period")
    parser.add_argument("--opportunities", action="store_true",
                       help="Show opportunities only")
    parser.add_argument("--issues", action="store_true",
                       help="Show issues only")

    args = parser.parse_args()

    # Initialize agent
    agent = AnalysisAgent(args.client)

    # Run analysis
    report = agent.get_full_analysis(
        args.start_date,
        args.end_date,
        compare_previous=args.compare_previous
    )

    # Print report
    agent.print_analysis_report(report)

    # Export if requested
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(report.to_dict(), f, ensure_ascii=False, indent=2)
        print(f"\n✅ Report exported to: {args.output}")


if __name__ == "__main__":
    main()
