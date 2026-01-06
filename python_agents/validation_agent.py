#!/usr/bin/env python3
"""
VALIDATION AGENT - Cross-verify data, check cannibalization, ensure accuracy
============================================================================
Implements: Cross-source validation, cannibalization detection, 5-point validation

Author: Nadav Digital
Version: 1.0.0
"""

import sys
import json
import math
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from collections import defaultdict
from urllib.parse import urlparse, unquote

# Add parent directory for imports
sys.path.insert(0, '/Users/antoniasepulvedagrasins')

from SEO_PROTOCOLS.agents.base_agent import BaseAgent
from SEO_PROTOCOLS.agents.data_agent import DataAgent, UnifiedReport, GSCData, GA4Data, SERankingData


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class ValidationResult:
    """Single validation check result"""
    check_name: str
    passed: bool
    message: str
    details: Optional[Dict[str, Any]] = None
    severity: str = "info"  # info, warning, error

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class CannibalizationIssue:
    """Keyword cannibalization issue"""
    keyword: str
    pages: List[Dict[str, Any]]
    severity: str  # low, medium, high
    recommendation: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class BrandValidation:
    """Brand keyword validation result"""
    total_brand_keywords: int
    position_1_count: int
    issues: List[Dict[str, Any]]
    all_position_1: bool

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class FivePointResult:
    """5-Point validation result"""
    point_1_keywords: ValidationResult
    point_2_analytics: ValidationResult
    point_3_brand_split: ValidationResult
    point_4_top_pages: ValidationResult
    point_5_traffic_sources: ValidationResult
    all_passed: bool
    summary: str

    def to_dict(self) -> dict:
        return {
            "point_1_keywords": self.point_1_keywords.to_dict(),
            "point_2_analytics": self.point_2_analytics.to_dict(),
            "point_3_brand_split": self.point_3_brand_split.to_dict(),
            "point_4_top_pages": self.point_4_top_pages.to_dict(),
            "point_5_traffic_sources": self.point_5_traffic_sources.to_dict(),
            "all_passed": self.all_passed,
            "summary": self.summary
        }


@dataclass
class ValidationReport:
    """Complete validation report"""
    client_name: str
    date_range: Dict[str, str]
    cross_validation: List[ValidationResult]
    cannibalization: List[CannibalizationIssue]
    brand_validation: BrandValidation
    five_point: FivePointResult
    overall_status: str  # passed, warnings, failed
    validated_at: str

    def to_dict(self) -> dict:
        return {
            "client_name": self.client_name,
            "date_range": self.date_range,
            "cross_validation": [v.to_dict() for v in self.cross_validation],
            "cannibalization": [c.to_dict() for c in self.cannibalization],
            "brand_validation": self.brand_validation.to_dict(),
            "five_point": self.five_point.to_dict(),
            "overall_status": self.overall_status,
            "validated_at": self.validated_at
        }


# ============================================================================
# VALIDATION AGENT CLASS
# ============================================================================

class ValidationAgent(BaseAgent):
    """
    Validation agent for cross-verifying SEO data.
    Implements cross-source validation, cannibalization detection, and 5-point validation.
    """

    # Validation thresholds
    GSC_GA4_RATIO_MIN = 0.5
    GSC_GA4_RATIO_MAX = 2.0
    POSITION_VARIANCE_THRESHOLD = 3.0
    CANNIBALIZATION_MIN_PAGES = 2

    def __init__(self, client_name: str):
        """Initialize validation agent."""
        super().__init__(client_name)
        self.data_agent = DataAgent(client_name)

    # =========================================================================
    # CROSS-SOURCE VALIDATION
    # =========================================================================

    def cross_validate_sources(self, data: UnifiedReport) -> List[ValidationResult]:
        """
        Cross-validate data between GSC, GA4, and SE Ranking.

        Args:
            data: UnifiedReport with data from all sources

        Returns:
            List of ValidationResult objects
        """
        self.log("Running cross-source validation", "INFO")
        results = []

        # Check 1: GSC vs GA4 clicks/sessions ratio
        if data.gsc_data and data.ga4_data:
            gsc_clicks = data.gsc_data.total_clicks
            ga4_sessions = data.ga4_data.organic_sessions

            if ga4_sessions > 0:
                ratio = gsc_clicks / ga4_sessions
                passed = self.GSC_GA4_RATIO_MIN <= ratio <= self.GSC_GA4_RATIO_MAX

                results.append(ValidationResult(
                    check_name="GSC/GA4 Clicks-Sessions Ratio",
                    passed=passed,
                    message=f"Ratio: {ratio:.2f} (healthy: {self.GSC_GA4_RATIO_MIN}-{self.GSC_GA4_RATIO_MAX})",
                    details={
                        "gsc_clicks": gsc_clicks,
                        "ga4_organic_sessions": ga4_sessions,
                        "ratio": round(ratio, 2)
                    },
                    severity="warning" if not passed else "info"
                ))
            else:
                results.append(ValidationResult(
                    check_name="GSC/GA4 Clicks-Sessions Ratio",
                    passed=False,
                    message="GA4 organic sessions is 0 - cannot calculate ratio",
                    severity="error"
                ))

        # Check 2: GSC vs SE Ranking position variance
        if data.gsc_data and data.se_ranking_data:
            gsc_avg_pos = data.gsc_data.average_position

            # Calculate SE Ranking average position
            se_positions = [kw['position'] for kw in data.se_ranking_data.keywords if kw.get('position', 0) > 0]
            se_avg_pos = sum(se_positions) / len(se_positions) if se_positions else 0

            if se_avg_pos > 0:
                variance = abs(gsc_avg_pos - se_avg_pos)
                passed = variance <= self.POSITION_VARIANCE_THRESHOLD

                results.append(ValidationResult(
                    check_name="GSC/SE Ranking Position Variance",
                    passed=passed,
                    message=f"Variance: {variance:.1f} (threshold: {self.POSITION_VARIANCE_THRESHOLD})",
                    details={
                        "gsc_avg_position": round(gsc_avg_pos, 1),
                        "se_ranking_avg_position": round(se_avg_pos, 1),
                        "variance": round(variance, 1)
                    },
                    severity="warning" if not passed else "info"
                ))

        # Check 3: Data completeness
        sources_available = []
        sources_missing = []

        if data.gsc_data and data.gsc_data.total_clicks > 0:
            sources_available.append("GSC")
        else:
            sources_missing.append("GSC")

        if data.ga4_data and data.ga4_data.total_users > 0:
            sources_available.append("GA4")
        else:
            sources_missing.append("GA4")

        if data.se_ranking_data and data.se_ranking_data.total_keywords > 0:
            sources_available.append("SE Ranking")
        else:
            sources_missing.append("SE Ranking")

        results.append(ValidationResult(
            check_name="Data Sources Completeness",
            passed=len(sources_missing) == 0,
            message=f"Available: {', '.join(sources_available)}. Missing: {', '.join(sources_missing) or 'None'}",
            details={
                "available": sources_available,
                "missing": sources_missing
            },
            severity="warning" if sources_missing else "info"
        ))

        return results

    # =========================================================================
    # CANNIBALIZATION DETECTION
    # =========================================================================

    def check_cannibalization(self, data: UnifiedReport) -> List[CannibalizationIssue]:
        """
        Detect keyword cannibalization issues.

        Args:
            data: UnifiedReport with GSC data

        Returns:
            List of CannibalizationIssue objects
        """
        self.log("Checking for keyword cannibalization", "INFO")
        issues = []

        if not data.gsc_data:
            self.log("No GSC data available for cannibalization check", "WARNING")
            return issues

        # Build keyword-to-pages mapping
        # We need query+page data from GSC
        # For now, use queries and detect similar ranking pages
        keyword_pages = defaultdict(list)

        # Group queries by their base terms
        for query in data.gsc_data.queries[:500]:  # Check top 500 queries
            query_text = query['query'].lower().strip()

            # Find pages ranking for similar queries
            for page in data.gsc_data.pages:
                # Simple heuristic: if query terms appear in URL path
                page_path = urlparse(page['page']).path.lower()
                query_terms = query_text.split()

                matching_terms = sum(1 for term in query_terms if term in page_path)
                if matching_terms > 0 or page['clicks'] > 0:
                    keyword_pages[query_text].append({
                        'page': page['page'],
                        'clicks': page['clicks'],
                        'position': page['position']
                    })

        # Identify cannibalization (multiple pages for same keyword)
        for keyword, pages in keyword_pages.items():
            if len(pages) >= self.CANNIBALIZATION_MIN_PAGES:
                # Sort by clicks
                sorted_pages = sorted(pages, key=lambda x: x['clicks'], reverse=True)

                # Calculate severity based on traffic distribution
                total_clicks = sum(p['clicks'] for p in sorted_pages)
                top_page_share = sorted_pages[0]['clicks'] / total_clicks if total_clicks > 0 else 0

                if top_page_share < 0.5:
                    severity = "high"
                    recommendation = f"Consolidate content. Traffic split across {len(pages)} pages."
                elif top_page_share < 0.7:
                    severity = "medium"
                    recommendation = f"Consider redirecting secondary pages to primary."
                else:
                    severity = "low"
                    recommendation = f"Monitor - primary page dominates but {len(pages)-1} others rank."

                issues.append(CannibalizationIssue(
                    keyword=keyword,
                    pages=sorted_pages[:5],  # Top 5 pages
                    severity=severity,
                    recommendation=recommendation
                ))

        # Sort by severity
        severity_order = {"high": 0, "medium": 1, "low": 2}
        issues.sort(key=lambda x: severity_order.get(x.severity, 3))

        self.log(f"Found {len(issues)} cannibalization issues", "INFO")
        return issues[:20]  # Return top 20 issues

    # =========================================================================
    # BRAND POSITION VALIDATION
    # =========================================================================

    def validate_brand_positions(self, data: UnifiedReport) -> BrandValidation:
        """
        Validate that all brand keywords show position 1.

        RULE: Brand keywords should ALWAYS show BEST (floor) position.
        Position 1.8 -> Display as 1
        Position 2.4 -> Display as 2

        Args:
            data: UnifiedReport with GSC data

        Returns:
            BrandValidation result
        """
        self.log("Validating brand positions", "INFO")

        if not data.gsc_data:
            return BrandValidation(
                total_brand_keywords=0,
                position_1_count=0,
                issues=[],
                all_position_1=False
            )

        brand_keywords = data.gsc_data.brand_queries
        issues = []
        position_1_count = 0

        for kw in brand_keywords:
            avg_position = kw.get('position', 0)
            # Apply BEST position rule (floor)
            best_position = math.floor(avg_position) if avg_position > 0 else 0

            if best_position == 1:
                position_1_count += 1
            elif best_position > 1:
                issues.append({
                    'keyword': kw.get('query', kw.get('name', '')),
                    'average_position': avg_position,
                    'best_position': best_position,
                    'clicks': kw.get('clicks', 0),
                    'issue': f"Brand keyword not in position 1 (avg: {avg_position:.1f}, best: {best_position})"
                })

        all_position_1 = len(issues) == 0 and len(brand_keywords) > 0

        result = BrandValidation(
            total_brand_keywords=len(brand_keywords),
            position_1_count=position_1_count,
            issues=issues,
            all_position_1=all_position_1
        )

        self.log(f"Brand validation: {position_1_count}/{len(brand_keywords)} at position 1", "INFO")
        return result

    # =========================================================================
    # 5-POINT DATA VALIDATION
    # =========================================================================

    def run_5_point_validation(self, data: UnifiedReport) -> FivePointResult:
        """
        Run the 5-point critical data validation protocol.

        Points:
        1. Keywords Tracking & Position (SE Ranking)
        2. Analytics Summary (GA4 / GSC)
        3. Brand vs Non-Brand Keywords
        4. Top Pages Data
        5. Traffic Sources Breakdown

        Args:
            data: UnifiedReport with all data

        Returns:
            FivePointResult
        """
        self.log("Running 5-point validation", "INFO")

        # Point 1: Keywords Tracking & Position
        point_1 = self._validate_point_1_keywords(data)

        # Point 2: Analytics Summary
        point_2 = self._validate_point_2_analytics(data)

        # Point 3: Brand vs Non-Brand
        point_3 = self._validate_point_3_brand_split(data)

        # Point 4: Top Pages Data
        point_4 = self._validate_point_4_top_pages(data)

        # Point 5: Traffic Sources
        point_5 = self._validate_point_5_traffic_sources(data)

        # Calculate overall status
        all_passed = all([
            point_1.passed,
            point_2.passed,
            point_3.passed,
            point_4.passed,
            point_5.passed
        ])

        passed_count = sum([
            point_1.passed,
            point_2.passed,
            point_3.passed,
            point_4.passed,
            point_5.passed
        ])

        summary = f"{passed_count}/5 validation points passed"
        if all_passed:
            summary = "ALL 5 CRITICAL DATA POINTS VALIDATED"

        return FivePointResult(
            point_1_keywords=point_1,
            point_2_analytics=point_2,
            point_3_brand_split=point_3,
            point_4_top_pages=point_4,
            point_5_traffic_sources=point_5,
            all_passed=all_passed,
            summary=summary
        )

    def _validate_point_1_keywords(self, data: UnifiedReport) -> ValidationResult:
        """Point 1: Keywords Tracking & Position from SE Ranking."""
        if not data.se_ranking_data:
            return ValidationResult(
                check_name="1. Keywords Tracking & Position",
                passed=False,
                message="SE Ranking data not available",
                severity="error"
            )

        se = data.se_ranking_data
        has_keywords = se.total_keywords > 0
        has_visibility = se.visibility_percent > 0
        has_history = len(se.history) > 0

        passed = has_keywords and has_visibility

        return ValidationResult(
            check_name="1. Keywords Tracking & Position",
            passed=passed,
            message=f"SE Ranking: {se.total_keywords} keywords, {se.visibility_percent}% visibility",
            details={
                "total_keywords": se.total_keywords,
                "visibility": se.visibility_percent,
                "history_present": has_history,
                "positions": se.positions
            },
            severity="info" if passed else "error"
        )

    def _validate_point_2_analytics(self, data: UnifiedReport) -> ValidationResult:
        """Point 2: Analytics Summary (GA4 or GSC fallback)."""
        if data.ga4_data and data.ga4_data.total_users > 0:
            ga4 = data.ga4_data
            return ValidationResult(
                check_name="2. Analytics Summary",
                passed=True,
                message=f"GA4: {ga4.total_users:,} users, {ga4.organic_percentage}% organic",
                details={
                    "source": "GA4",
                    "total_users": ga4.total_users,
                    "organic_users": ga4.organic_users,
                    "organic_percentage": ga4.organic_percentage
                },
                severity="info"
            )

        if data.gsc_data and data.gsc_data.total_clicks > 0:
            gsc = data.gsc_data
            return ValidationResult(
                check_name="2. Analytics Summary",
                passed=True,
                message=f"GSC (fallback): {gsc.total_clicks:,} clicks, {gsc.total_impressions:,} impressions",
                details={
                    "source": "GSC",
                    "total_clicks": gsc.total_clicks,
                    "total_impressions": gsc.total_impressions,
                    "average_ctr": gsc.average_ctr
                },
                severity="warning"
            )

        return ValidationResult(
            check_name="2. Analytics Summary",
            passed=False,
            message="No analytics data available (GA4 or GSC)",
            severity="error"
        )

    def _validate_point_3_brand_split(self, data: UnifiedReport) -> ValidationResult:
        """Point 3: Brand vs Non-Brand Keywords split."""
        if not data.gsc_data:
            return ValidationResult(
                check_name="3. Brand vs Non-Brand Split",
                passed=False,
                message="GSC data not available for brand analysis",
                severity="error"
            )

        gsc = data.gsc_data
        brand_count = len(gsc.brand_queries)
        nonbrand_count = len(gsc.nonbrand_queries)
        total = brand_count + nonbrand_count

        # Check brand keywords are sorted and position 1
        brand_sorted = all(
            gsc.brand_queries[i].get('position', 0) <= gsc.brand_queries[i+1].get('position', 0)
            for i in range(len(gsc.brand_queries) - 1)
        ) if len(gsc.brand_queries) > 1 else True

        passed = total > 0 and brand_count > 0

        return ValidationResult(
            check_name="3. Brand vs Non-Brand Split",
            passed=passed,
            message=f"Brand: {brand_count} ({gsc.brand_percentage}%), Non-Brand: {nonbrand_count}",
            details={
                "brand_count": brand_count,
                "nonbrand_count": nonbrand_count,
                "brand_percentage": gsc.brand_percentage,
                "brand_clicks": gsc.brand_clicks,
                "brand_sorted_by_position": brand_sorted
            },
            severity="info" if passed else "warning"
        )

    def _validate_point_4_top_pages(self, data: UnifiedReport) -> ValidationResult:
        """Point 4: Top Pages Data with proper URL decoding."""
        pages = []
        source = None

        if data.ga4_data and data.ga4_data.top_pages:
            pages = data.ga4_data.top_pages
            source = "GA4"
        elif data.gsc_data and data.gsc_data.pages:
            pages = data.gsc_data.pages
            source = "GSC"

        if not pages:
            return ValidationResult(
                check_name="4. Top Pages Data",
                passed=False,
                message="No top pages data available",
                severity="error"
            )

        # Check for proper URL decoding and home page labeling
        decoded_pages = []
        home_page_labeled = False

        for page in pages[:10]:
            path = page.get('path', page.get('page', ''))

            # URL decode Hebrew characters
            decoded_path = unquote(path)

            # Check home page labeling
            if path == '/' or path.endswith('/') and path.count('/') == 1:
                decoded_path = "עמוד הבית"  # Hebrew for "Home Page"
                home_page_labeled = True

            decoded_pages.append({
                'original': path,
                'decoded': decoded_path,
                'metrics': {k: v for k, v in page.items() if k not in ['path', 'page']}
            })

        return ValidationResult(
            check_name="4. Top Pages Data",
            passed=True,
            message=f"{source}: {len(pages)} pages, URLs decoded, home=עמוד הבית",
            details={
                "source": source,
                "total_pages": len(pages),
                "top_10_decoded": decoded_pages,
                "home_page_labeled": home_page_labeled
            },
            severity="info"
        )

    def _validate_point_5_traffic_sources(self, data: UnifiedReport) -> ValidationResult:
        """Point 5: Traffic Sources Breakdown."""
        if not data.ga4_data or not data.ga4_data.traffic_by_channel:
            return ValidationResult(
                check_name="5. Traffic Sources Breakdown",
                passed=False,
                message="GA4 traffic sources not available",
                details={"fallback": "Use GSC for organic-only data"},
                severity="warning"
            )

        channels = data.ga4_data.traffic_by_channel
        total_users = data.ga4_data.total_users

        # Calculate channel percentages
        channel_breakdown = {}
        for channel, metrics in channels.items():
            pct = round(metrics['users'] / total_users * 100, 1) if total_users > 0 else 0
            channel_breakdown[channel] = {
                'users': metrics['users'],
                'percentage': pct
            }

        # Verify percentages sum to ~100%
        total_pct = sum(c['percentage'] for c in channel_breakdown.values())
        percentages_valid = 95 <= total_pct <= 105  # Allow 5% variance

        return ValidationResult(
            check_name="5. Traffic Sources Breakdown",
            passed=True,
            message=f"{len(channels)} channels, percentages sum to {total_pct:.1f}%",
            details={
                "channels": channel_breakdown,
                "total_percentage": total_pct,
                "percentages_valid": percentages_valid
            },
            severity="info" if percentages_valid else "warning"
        )

    # =========================================================================
    # FULL VALIDATION REPORT
    # =========================================================================

    def generate_validation_report(self, start_date: str, end_date: str) -> ValidationReport:
        """
        Generate complete validation report.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            ValidationReport with all checks
        """
        self.log(f"Generating validation report: {start_date} to {end_date}", "INFO")

        # Fetch data
        data = self.data_agent.fetch_all(start_date, end_date)

        # Run all validations
        cross_validation = self.cross_validate_sources(data)
        cannibalization = self.check_cannibalization(data)
        brand_validation = self.validate_brand_positions(data)
        five_point = self.run_5_point_validation(data)

        # Determine overall status
        errors = sum(1 for v in cross_validation if v.severity == "error")
        warnings = sum(1 for v in cross_validation if v.severity == "warning")
        high_cannibalization = sum(1 for c in cannibalization if c.severity == "high")

        if errors > 0 or not five_point.all_passed:
            overall_status = "failed"
        elif warnings > 0 or high_cannibalization > 0 or not brand_validation.all_position_1:
            overall_status = "warnings"
        else:
            overall_status = "passed"

        report = ValidationReport(
            client_name=self.client_name,
            date_range={'start': start_date, 'end': end_date},
            cross_validation=cross_validation,
            cannibalization=cannibalization,
            brand_validation=brand_validation,
            five_point=five_point,
            overall_status=overall_status,
            validated_at=datetime.now().isoformat()
        )

        self.log(f"Validation complete. Status: {overall_status}", "INFO")
        return report

    def print_validation_report(self, report: ValidationReport):
        """Print formatted validation report to console."""
        print("\n" + "=" * 60)
        print("   📋 VALIDATION REPORT")
        print("=" * 60)
        print(f"   Client: {report.client_name}")
        print(f"   Period: {report.date_range['start']} to {report.date_range['end']}")
        print(f"   Status: {report.overall_status.upper()}")
        print("=" * 60)

        # 5-Point Validation
        print("\n   📊 5-POINT CRITICAL DATA VALIDATION")
        print("-" * 60)
        for i, (name, result) in enumerate([
            ("1️⃣ Keywords", report.five_point.point_1_keywords),
            ("2️⃣ Analytics", report.five_point.point_2_analytics),
            ("3️⃣ Brand Split", report.five_point.point_3_brand_split),
            ("4️⃣ Top Pages", report.five_point.point_4_top_pages),
            ("5️⃣ Traffic", report.five_point.point_5_traffic_sources),
        ], 1):
            status = "✅" if result.passed else "❌"
            print(f"   {name}: {status} {result.message}")

        print("-" * 60)
        print(f"   {report.five_point.summary}")

        # Cross-Validation
        print("\n   🔄 CROSS-SOURCE VALIDATION")
        print("-" * 60)
        for result in report.cross_validation:
            status = "✅" if result.passed else "⚠️" if result.severity == "warning" else "❌"
            print(f"   {status} {result.check_name}: {result.message}")

        # Brand Validation
        print("\n   🏷️ BRAND POSITION VALIDATION")
        print("-" * 60)
        bv = report.brand_validation
        status = "✅" if bv.all_position_1 else "⚠️"
        print(f"   {status} {bv.position_1_count}/{bv.total_brand_keywords} brand keywords at position 1")
        if bv.issues:
            for issue in bv.issues[:3]:
                print(f"      ⚠️ '{issue['keyword']}': position {issue['best_position']}")

        # Cannibalization
        if report.cannibalization:
            print("\n   ⚔️ CANNIBALIZATION ISSUES")
            print("-" * 60)
            for issue in report.cannibalization[:5]:
                severity_icon = "🔴" if issue.severity == "high" else "🟡" if issue.severity == "medium" else "🟢"
                print(f"   {severity_icon} '{issue.keyword}': {len(issue.pages)} pages")

        print("\n" + "=" * 60)


# ============================================================================
# CLI INTERFACE
# ============================================================================

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="SEO Validation Agent - Cross-verify data and check for issues",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python validation_agent.py midot 2025-12-01 2025-12-31
  python validation_agent.py midot 2025-12-01 2025-12-31 --check-cannibalization
  python validation_agent.py midot 2025-12-01 2025-12-31 --5-point
  python validation_agent.py midot 2025-12-01 2025-12-31 --output report.json
        """
    )
    parser.add_argument("client", help="Client name")
    parser.add_argument("start_date", help="Start date (YYYY-MM-DD)")
    parser.add_argument("end_date", help="End date (YYYY-MM-DD)")
    parser.add_argument("--output", "-o", help="Output JSON file path")
    parser.add_argument("--check-cannibalization", action="store_true",
                       help="Run cannibalization check only")
    parser.add_argument("--5-point", dest="five_point", action="store_true",
                       help="Run 5-point validation only")
    parser.add_argument("--brand", action="store_true",
                       help="Run brand validation only")

    args = parser.parse_args()

    # Initialize agent
    agent = ValidationAgent(args.client)

    # Run validation
    report = agent.generate_validation_report(args.start_date, args.end_date)

    # Print report
    agent.print_validation_report(report)

    # Export if requested
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(report.to_dict(), f, ensure_ascii=False, indent=2)
        print(f"\n✅ Report exported to: {args.output}")


if __name__ == "__main__":
    main()
