#!/usr/bin/env python3
"""
DATA AGENT - Extract data from GSC, GA4, SE Ranking
====================================================
Core data extraction agent for all SEO metrics.

Author: Nadav Digital
Version: 1.0.0
"""

import sys
import json
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add parent directory for imports
sys.path.insert(0, '/Users/antoniasepulvedagrasins')

from SEO_PROTOCOLS.agents.base_agent import (
    BaseAgent,
    GSC_CREDENTIALS_PATH,
    SE_RANKING_DATA_API_BASE,
    SE_RANKING_PROJECT_API_BASE,
)

# Google API imports
try:
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    from google.analytics.data_v1beta import BetaAnalyticsDataClient
    from google.analytics.data_v1beta.types import (
        RunReportRequest,
        DateRange,
        Dimension,
        Metric,
        FilterExpression,
        Filter,
    )
    GOOGLE_APIS_AVAILABLE = True
except ImportError:
    GOOGLE_APIS_AVAILABLE = False
    print("Warning: Google APIs not available. Install with: pip install google-api-python-client google-analytics-data")


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class GSCData:
    """Google Search Console data container"""
    total_clicks: int
    total_impressions: int
    average_ctr: float
    average_position: float
    queries: List[Dict[str, Any]]
    pages: List[Dict[str, Any]]
    brand_queries: List[Dict[str, Any]]
    nonbrand_queries: List[Dict[str, Any]]
    brand_clicks: int
    brand_percentage: float
    date_range: Dict[str, str]
    fetched_at: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class GA4Data:
    """Google Analytics 4 data container"""
    total_users: int
    total_sessions: int
    total_pageviews: int
    organic_users: int
    organic_sessions: int
    organic_percentage: float
    traffic_by_channel: Dict[str, Dict[str, int]]
    top_pages: List[Dict[str, Any]]
    date_range: Dict[str, str]
    fetched_at: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class SERankingData:
    """SE Ranking data container"""
    total_keywords: int
    visibility_percent: float
    domain_trust: Optional[float]
    positions: Dict[str, int]  # pos1, top3, top5, top10, top20
    movement: Dict[str, int]  # up, down, stable
    keywords: List[Dict[str, Any]]
    history: List[Dict[str, Any]]
    fetched_at: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class UnifiedReport:
    """Combined data from all sources"""
    client_name: str
    domain: str
    date_range: Dict[str, str]
    gsc_data: Optional[GSCData]
    ga4_data: Optional[GA4Data]
    se_ranking_data: Optional[SERankingData]
    warnings: List[str]
    fetched_at: str

    def to_dict(self) -> dict:
        return {
            "client_name": self.client_name,
            "domain": self.domain,
            "date_range": self.date_range,
            "gsc_data": self.gsc_data.to_dict() if self.gsc_data else None,
            "ga4_data": self.ga4_data.to_dict() if self.ga4_data else None,
            "se_ranking_data": self.se_ranking_data.to_dict() if self.se_ranking_data else None,
            "warnings": self.warnings,
            "fetched_at": self.fetched_at
        }


# ============================================================================
# DATA AGENT CLASS
# ============================================================================

class DataAgent(BaseAgent):
    """
    Data extraction agent for GSC, GA4, and SE Ranking.
    Fetches and structures SEO data from all available sources.
    """

    def __init__(self, client_name: str):
        """Initialize data agent with client configuration."""
        super().__init__(client_name)
        self.gsc_service = None
        self.ga4_client = None
        self._init_services()

    def _init_services(self):
        """Initialize API services."""
        if not GOOGLE_APIS_AVAILABLE:
            self.log("Google APIs not available", "WARNING")
            return

        try:
            # GSC Service
            credentials = service_account.Credentials.from_service_account_file(
                self.credentials.gsc_credentials_path,
                scopes=['https://www.googleapis.com/auth/webmasters.readonly']
            )
            self.gsc_service = build('searchconsole', 'v1', credentials=credentials)
            self.log("GSC service initialized", "INFO")
        except Exception as e:
            self.log(f"Failed to init GSC: {e}", "ERROR")

        try:
            # GA4 Service (if property available)
            if self.client_config.ga4_property_id:
                self.ga4_client = BetaAnalyticsDataClient.from_service_account_file(
                    self.credentials.gsc_credentials_path
                )
                self.log("GA4 service initialized", "INFO")
        except Exception as e:
            self.log(f"Failed to init GA4: {e}", "WARNING")

    # =========================================================================
    # GSC DATA FETCHING
    # =========================================================================

    def fetch_gsc_data(self, start_date: str, end_date: str) -> Optional[GSCData]:
        """
        Fetch data from Google Search Console.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            GSCData object or None if failed
        """
        cache_key = self._cache_key("gsc", start_date, end_date)
        cached = self.get_cached(cache_key)
        if cached:
            return GSCData(**cached)

        if not self.gsc_service:
            self.log("GSC service not available", "ERROR")
            return None

        self.log(f"Fetching GSC data: {start_date} to {end_date}", "INFO")

        try:
            site_url = self.client_config.gsc_property

            # Step 1: Get TOTAL clicks/impressions (without dimensions - accurate!)
            total_response = self.gsc_service.searchanalytics().query(
                siteUrl=site_url,
                body={
                    'startDate': start_date,
                    'endDate': end_date,
                    'rowLimit': 1
                }
            ).execute()

            total_row = total_response.get('rows', [{}])[0]
            total_clicks = int(total_row.get('clicks', 0))
            total_impressions = int(total_row.get('impressions', 0))
            average_ctr = round(total_row.get('ctr', 0) * 100, 2)
            average_position = round(total_row.get('position', 0), 1)

            # Step 2: Get query breakdown (may be filtered by Google)
            query_response = self.gsc_service.searchanalytics().query(
                siteUrl=site_url,
                body={
                    'startDate': start_date,
                    'endDate': end_date,
                    'dimensions': ['query'],
                    'rowLimit': 25000
                }
            ).execute()

            queries = []
            for row in query_response.get('rows', []):
                queries.append({
                    'query': row['keys'][0],
                    'clicks': int(row.get('clicks', 0)),
                    'impressions': int(row.get('impressions', 0)),
                    'ctr': round(row.get('ctr', 0) * 100, 2),
                    'position': round(row.get('position', 0), 1)
                })

            # Step 3: Get page breakdown
            page_response = self.gsc_service.searchanalytics().query(
                siteUrl=site_url,
                body={
                    'startDate': start_date,
                    'endDate': end_date,
                    'dimensions': ['page'],
                    'rowLimit': 1000
                }
            ).execute()

            pages = []
            for row in page_response.get('rows', []):
                pages.append({
                    'page': row['keys'][0],
                    'clicks': int(row.get('clicks', 0)),
                    'impressions': int(row.get('impressions', 0)),
                    'ctr': round(row.get('ctr', 0) * 100, 2),
                    'position': round(row.get('position', 0), 1)
                })

            # Step 4: Categorize brand vs non-brand
            brand_terms = [t.lower() for t in self.client_config.brand_terms]
            brand_queries = []
            nonbrand_queries = []
            brand_clicks = 0

            for q in queries:
                query_lower = q['query'].lower()
                is_brand = any(term in query_lower for term in brand_terms)
                if is_brand:
                    brand_queries.append(q)
                    brand_clicks += q['clicks']
                else:
                    nonbrand_queries.append(q)

            brand_percentage = round((brand_clicks / total_clicks * 100) if total_clicks > 0 else 0, 1)

            gsc_data = GSCData(
                total_clicks=total_clicks,
                total_impressions=total_impressions,
                average_ctr=average_ctr,
                average_position=average_position,
                queries=queries,
                pages=pages,
                brand_queries=brand_queries,
                nonbrand_queries=nonbrand_queries,
                brand_clicks=brand_clicks,
                brand_percentage=brand_percentage,
                date_range={'start': start_date, 'end': end_date},
                fetched_at=datetime.now().isoformat()
            )

            self.cache_result(cache_key, gsc_data.to_dict())
            self.log(f"GSC: {total_clicks:,} clicks, {len(queries)} queries", "INFO")
            return gsc_data

        except Exception as e:
            self.log(f"GSC fetch failed: {e}", "ERROR")
            return None

    # =========================================================================
    # GA4 DATA FETCHING
    # =========================================================================

    def fetch_ga4_data(self, start_date: str, end_date: str) -> Optional[GA4Data]:
        """
        Fetch data from Google Analytics 4.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            GA4Data object or None if failed
        """
        if not self.client_config.ga4_property_id:
            self.log("GA4 property not configured for this client", "WARNING")
            return None

        cache_key = self._cache_key("ga4", start_date, end_date)
        cached = self.get_cached(cache_key)
        if cached:
            return GA4Data(**cached)

        if not self.ga4_client:
            self.log("GA4 client not available", "ERROR")
            return None

        self.log(f"Fetching GA4 data: {start_date} to {end_date}", "INFO")

        try:
            property_id = f"properties/{self.client_config.ga4_property_id}"

            # Request 1: Total traffic
            total_request = RunReportRequest(
                property=property_id,
                date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
                dimensions=[Dimension(name="sessionDefaultChannelGroup")],
                metrics=[
                    Metric(name="totalUsers"),
                    Metric(name="sessions"),
                    Metric(name="screenPageViews"),
                ]
            )
            total_response = self.ga4_client.run_report(total_request)

            # Parse channel data
            traffic_by_channel = {}
            total_users = 0
            total_sessions = 0
            total_pageviews = 0
            organic_users = 0
            organic_sessions = 0

            for row in total_response.rows:
                channel = row.dimension_values[0].value
                users = int(row.metric_values[0].value)
                sessions = int(row.metric_values[1].value)
                pageviews = int(row.metric_values[2].value)

                traffic_by_channel[channel] = {
                    'users': users,
                    'sessions': sessions,
                    'pageviews': pageviews
                }

                total_users += users
                total_sessions += sessions
                total_pageviews += pageviews

                if channel == "Organic Search":
                    organic_users = users
                    organic_sessions = sessions

            organic_percentage = round((organic_users / total_users * 100) if total_users > 0 else 0, 1)

            # Request 2: Top pages (organic only)
            pages_request = RunReportRequest(
                property=property_id,
                date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
                dimensions=[Dimension(name="pagePath")],
                metrics=[
                    Metric(name="screenPageViews"),
                    Metric(name="totalUsers"),
                    Metric(name="sessions"),
                ],
                dimension_filter=FilterExpression(
                    filter=Filter(
                        field_name="sessionDefaultChannelGroup",
                        string_filter=Filter.StringFilter(value="Organic Search")
                    )
                ),
                limit=50
            )
            pages_response = self.ga4_client.run_report(pages_request)

            top_pages = []
            for row in pages_response.rows:
                path = row.dimension_values[0].value
                top_pages.append({
                    'path': path,
                    'pageviews': int(row.metric_values[0].value),
                    'users': int(row.metric_values[1].value),
                    'sessions': int(row.metric_values[2].value)
                })

            ga4_data = GA4Data(
                total_users=total_users,
                total_sessions=total_sessions,
                total_pageviews=total_pageviews,
                organic_users=organic_users,
                organic_sessions=organic_sessions,
                organic_percentage=organic_percentage,
                traffic_by_channel=traffic_by_channel,
                top_pages=top_pages,
                date_range={'start': start_date, 'end': end_date},
                fetched_at=datetime.now().isoformat()
            )

            self.cache_result(cache_key, ga4_data.to_dict())
            self.log(f"GA4: {total_users:,} users, {organic_percentage}% organic", "INFO")
            return ga4_data

        except Exception as e:
            self.log(f"GA4 fetch failed: {e}", "ERROR")
            return None

    # =========================================================================
    # SE RANKING DATA FETCHING
    # =========================================================================

    def fetch_se_ranking_data(self) -> Optional[SERankingData]:
        """
        Fetch data from SE Ranking.

        Returns:
            SERankingData object or None if failed
        """
        if not self.client_config.se_ranking_site_id:
            self.log("SE Ranking not configured for this client", "WARNING")
            return None

        cache_key = self._cache_key("seranking", "latest")
        cached = self.get_cached(cache_key)
        if cached:
            return SERankingData(**cached)

        self.log("Fetching SE Ranking data", "INFO")

        try:
            site_id = self.client_config.se_ranking_site_id
            headers = {"Authorization": f"Token {self.credentials.se_ranking_project_key}"}

            # Request 1: Stats (visibility, domain trust)
            stats_url = f"{SE_RANKING_PROJECT_API_BASE}/sites/{site_id}/stat"
            stats_response = requests.get(stats_url, headers=headers, timeout=30)

            if stats_response.status_code == 403:
                self.log("SE Ranking API returned 403 - check API key", "ERROR")
                return None

            stats_response.raise_for_status()
            stats = stats_response.json()

            # Request 2: Current positions with landing pages
            positions_url = f"{SE_RANKING_PROJECT_API_BASE}/sites/{site_id}/positions?with_landing_pages=1&with_serp_features=1"
            positions_response = requests.get(positions_url, headers=headers, timeout=30)
            positions_response.raise_for_status()
            positions_data = positions_response.json()

            # Request 3: Position history (18 months)
            history_start = (datetime.now() - timedelta(days=540)).strftime("%Y-%m-%d")
            history_url = f"{SE_RANKING_PROJECT_API_BASE}/sites/{site_id}/positions/history?date_from={history_start}"
            history_response = requests.get(history_url, headers=headers, timeout=30)
            history_response.raise_for_status()
            history_data = history_response.json()

            # Parse keywords and positions
            keywords = []
            pos_counts = {"pos1": 0, "top3": 0, "top5": 0, "top10": 0, "top20": 0}
            movement = {"up": 0, "down": 0, "stable": 0}

            # Build keyword data from positions
            if positions_data and len(positions_data) > 0:
                for kw_data in positions_data[0].get('keywords', []):
                    kw_name = kw_data.get('name', '')
                    position = kw_data.get('pos', 0)
                    volume = kw_data.get('volume', 0)
                    landing_pages = kw_data.get('landing_pages', [])
                    landing_url = landing_pages[0].get('url', '') if landing_pages else ''

                    # Count positions
                    if position and position > 0:
                        if position == 1:
                            pos_counts["pos1"] += 1
                        if position <= 3:
                            pos_counts["top3"] += 1
                        if position <= 5:
                            pos_counts["top5"] += 1
                        if position <= 10:
                            pos_counts["top10"] += 1
                        if position <= 20:
                            pos_counts["top20"] += 1

                    # Track movement (compare with previous position if available)
                    prev_pos = kw_data.get('prev_pos', position)
                    if prev_pos and position:
                        if position < prev_pos:
                            movement["up"] += 1
                        elif position > prev_pos:
                            movement["down"] += 1
                        else:
                            movement["stable"] += 1

                    keywords.append({
                        'name': kw_name,
                        'position': position,
                        'previous_position': prev_pos,
                        'volume': volume,
                        'landing_page': landing_url,
                        'serp_features': kw_data.get('serp_features', [])
                    })

            # Parse visibility from stats
            visibility = stats.get('visibility', {})
            visibility_percent = round(visibility.get('percent', 0), 2) if isinstance(visibility, dict) else round(float(visibility or 0), 2)

            se_data = SERankingData(
                total_keywords=len(keywords),
                visibility_percent=visibility_percent,
                domain_trust=stats.get('domain_trust'),
                positions=pos_counts,
                movement=movement,
                keywords=keywords,
                history=history_data if isinstance(history_data, list) else [],
                fetched_at=datetime.now().isoformat()
            )

            self.cache_result(cache_key, se_data.to_dict())
            self.log(f"SE Ranking: {len(keywords)} keywords, {visibility_percent}% visibility", "INFO")
            return se_data

        except requests.exceptions.RequestException as e:
            self.log(f"SE Ranking fetch failed: {e}", "ERROR")
            return None

    # =========================================================================
    # UNIFIED DATA FETCHING
    # =========================================================================

    def fetch_all(self, start_date: str, end_date: str, parallel: bool = True) -> UnifiedReport:
        """
        Fetch data from all available sources.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            parallel: Whether to fetch in parallel (default: True)

        Returns:
            UnifiedReport with all data
        """
        self.log(f"Starting unified fetch for {self.client_name}", "INFO")
        warnings = []

        gsc_data = None
        ga4_data = None
        se_data = None

        if parallel:
            # Parallel fetching
            with ThreadPoolExecutor(max_workers=3) as executor:
                futures = {
                    executor.submit(self.fetch_gsc_data, start_date, end_date): "gsc",
                    executor.submit(self.fetch_ga4_data, start_date, end_date): "ga4",
                    executor.submit(self.fetch_se_ranking_data): "se_ranking"
                }

                for future in as_completed(futures):
                    source = futures[future]
                    try:
                        result = future.result()
                        if source == "gsc":
                            gsc_data = result
                        elif source == "ga4":
                            ga4_data = result
                        elif source == "se_ranking":
                            se_data = result

                        if result is None:
                            warnings.append(f"{source.upper()} data not available")
                    except Exception as e:
                        warnings.append(f"{source.upper()} fetch error: {str(e)}")
        else:
            # Sequential fetching
            gsc_data = self.fetch_gsc_data(start_date, end_date)
            if not gsc_data:
                warnings.append("GSC data not available")

            ga4_data = self.fetch_ga4_data(start_date, end_date)
            if not ga4_data:
                warnings.append("GA4 data not available")

            se_data = self.fetch_se_ranking_data()
            if not se_data:
                warnings.append("SE Ranking data not available")

        report = UnifiedReport(
            client_name=self.client_name,
            domain=self.client_config.domain,
            date_range={'start': start_date, 'end': end_date},
            gsc_data=gsc_data,
            ga4_data=ga4_data,
            se_ranking_data=se_data,
            warnings=warnings,
            fetched_at=datetime.now().isoformat()
        )

        self.log(f"Unified fetch complete. Warnings: {len(warnings)}", "INFO")
        return report

    def export_to_json(self, report: UnifiedReport, output_path: str) -> str:
        """
        Export report to JSON file.

        Args:
            report: UnifiedReport to export
            output_path: Output file path

        Returns:
            Path to exported file
        """
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report.to_dict(), f, ensure_ascii=False, indent=2)

        self.log(f"Exported report to {output_path}", "INFO")
        return output_path


# ============================================================================
# CLI INTERFACE
# ============================================================================

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="SEO Data Agent - Extract data from GSC, GA4, SE Ranking",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python data_agent.py midot 2025-12-01 2025-12-31
  python data_agent.py midot 2025-12-01 2025-12-31 --output report.json
  python data_agent.py midot 2025-12-01 2025-12-31 --source gsc
  python data_agent.py --list
        """
    )
    parser.add_argument("client", nargs="?", help="Client name")
    parser.add_argument("start_date", nargs="?", help="Start date (YYYY-MM-DD)")
    parser.add_argument("end_date", nargs="?", help="End date (YYYY-MM-DD)")
    parser.add_argument("--output", "-o", help="Output JSON file path")
    parser.add_argument("--source", "-s", choices=["gsc", "ga4", "seranking", "all"],
                       default="all", help="Data source to fetch")
    parser.add_argument("--list", action="store_true", help="List available clients")
    parser.add_argument("--no-cache", action="store_true", help="Disable cache")

    args = parser.parse_args()

    if args.list:
        print("\n📋 Available Clients:")
        print("=" * 50)
        for client in BaseAgent.list_clients():
            info = BaseAgent.get_client_info(client)
            status = "🟢" if info.get("ga4_property") else "🟡" if info.get("se_ranking_id") else "🔴"
            print(f"  {status} {client}")
        print()
        return

    if not args.client or not args.start_date or not args.end_date:
        parser.print_help()
        return

    # Initialize agent
    agent = DataAgent(args.client)

    if args.no_cache:
        agent.clear_cache()

    # Fetch data based on source
    if args.source == "gsc":
        data = agent.fetch_gsc_data(args.start_date, args.end_date)
        result = data.to_dict() if data else {"error": "GSC fetch failed"}
    elif args.source == "ga4":
        data = agent.fetch_ga4_data(args.start_date, args.end_date)
        result = data.to_dict() if data else {"error": "GA4 fetch failed"}
    elif args.source == "seranking":
        data = agent.fetch_se_ranking_data()
        result = data.to_dict() if data else {"error": "SE Ranking fetch failed"}
    else:
        report = agent.fetch_all(args.start_date, args.end_date)
        result = report.to_dict()

    # Output
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n✅ Data exported to: {args.output}")
    else:
        print("\n📊 Data Agent Results:")
        print("=" * 60)
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
