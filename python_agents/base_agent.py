#!/usr/bin/env python3
"""
BASE AGENT - Shared utilities for all SEO/GEO agents
====================================================
Provides: credentials, client config, logging, caching

Author: Nadav Digital
Version: 1.0.0
"""

import os
import sys
import json
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from pathlib import Path

# Add parent directory for imports
sys.path.insert(0, '/Users/antoniasepulvedagrasins')

# ============================================================================
# CONFIGURATION CONSTANTS
# ============================================================================

# Credentials
GSC_CREDENTIALS_PATH = "/Users/antoniasepulvedagrasins/Downloads/nd-digital-416811-540e74f72639 (1).json"
SE_RANKING_DATA_API_KEY = "71d577cb-14f4-fb22-3d50-1ed2919458f6"
SE_RANKING_PROJECT_API_KEY = "52adfc67e785be54defc2ece910c69965513bbf9"

# API Endpoints
SE_RANKING_DATA_API_BASE = "https://api.seranking.com/v1"
SE_RANKING_PROJECT_API_BASE = "https://api4.seranking.com"

# Cache settings
CACHE_DIR = Path("/Users/antoniasepulvedagrasins/.seo_agent_cache")
CACHE_TTL_HOURS = 6

# Client Property Mapping (GSC URLs)
PROPERTY_MAP = {
    "aa-orthopedics": "https://aa-orthopedics.co.il/",
    "amosziv": "https://www.amosziv.co.il/",
    "anbar": "https://anbar.co.il/",
    "barefoot": "https://barefootcozumel.com/",
    "barefootcozumel": "https://barefootcozumel.com/",
    "building": "https://www.building.org.il/",
    "cardioteam": "https://cardioteam.co.il/",
    "chery": "https://cheryisrael.co.il/",
    "cheryisrael": "https://cheryisrael.co.il/",
    "experis": "https://experis.co.il/",
    "fency": "https://www.fency.co.il/",
    "intech": "https://intech.org.il/",
    "leumit": "https://leumit.co.il/",
    "manpower": "https://manpower.co.il/",
    "manpowercare": "https://manpowercare.co.il/",
    "manpowergroup": "https://manpowergroup.co.il/",
    "ultima": "https://ultimaschool.co.il/",
    "ultimaschool": "https://ultimaschool.co.il/",
    "admati": "https://admati.com/",
    "bespirit": "https://bespirit.co.il/",
    "deasy": "https://deasy.co.il/",
    "midot": "https://midot.co.il/",
    "moya": "https://moya-cbd.com/",
    "moya-cbd": "https://moya-cbd.com/",
    "montopay": "https://montopay.com/",
    "qilates": "https://www.qilates.co.il/",
    "justsocial": "https://justsocial.io/"
}

# SE Ranking Project IDs
SE_RANKING_PROJECTS = {
    "aa-orthopedics.co.il": {"id": 8020007, "keywords": 109},
    "anbar.co.il": {"id": 8020013, "keywords": 71},
    "barefootcozumel.com": {"id": 8020022, "keywords": 52},
    "building.org.il": {"id": 8020025, "keywords": 81},
    "cardioteam.co.il": {"id": 8020028, "keywords": 84},
    "cheryisrael.co.il": {"id": 8020031, "keywords": 125},
    "experis.co.il": {"id": 8020034, "keywords": 32},
    "fency.co.il": {"id": 8020037, "keywords": 70},
    "intech.org.il": {"id": 8020043, "keywords": 34},
    "leumit.co.il": {"id": 8020049, "keywords": 110},
    "manpower.co.il": {"id": 8020052, "keywords": 152},
    "manpowercare.co.il": {"id": 8020055, "keywords": 44},
    "ultimaschool.co.il": {"id": 8020277, "keywords": 56},
    "admati.com": {"id": 8039906, "keywords": 56},
    "manpowergroup.co.il": {"id": 8687480, "keywords": 28},
    "amosziv.co.il": {"id": 8861672, "keywords": 60},
    "bespirit.co.il": {"id": 9114008, "keywords": 160},
    "deasy.co.il": {"id": 9325103, "keywords": 104},
    "midot.co.il": {"id": 9433250, "keywords": 61},
    "moya-cbd.com": {"id": 9433286, "keywords": 59},
    "experis-academy": {"id": 9483179, "keywords": 63},
    "experis-cyber": {"id": 9483197, "keywords": 48},
    "montopay.com": {"id": 9702128, "keywords": 99},
    "qilates.co.il": {"id": 10082909, "keywords": 47},
    "justsocial.io": {"id": 10638554, "keywords": 1}
}

# Brand Keywords for Brand/Non-Brand Categorization
BRAND_KEYWORDS_MAP = {
    "https://midot.co.il/": ["מידות", "midot", "מכון מידות", "חברת מידות", "nhsu", "אתר מידות"],
    "https://www.amosziv.co.il/": ["עמוס זיו", "amos ziv", "amosziv", "dr amos ziv"],
    "https://bespirit.co.il/": ["בספיריט", "bespirit", "be spirit"],
    "https://aa-orthopedics.co.il/": ["aa", "א.א", "aa אורתופדיה"],
    "https://anbar.co.il/": ["ענבר", "anbar", "חברת ענבר"],
    "https://www.building.org.il/": ["building", "בילדינג", "איגוד קבלנים"],
    "https://cardioteam.co.il/": ["cardioteam", "קרדיוטים"],
    "https://www.fency.co.il/": ["fency", "פנסי"],
    "https://manpowercare.co.il/": ["manpowercare", "מנפאוור קר"],
    "https://montopay.com/": ["montopay", "מונטופיי"],
    "https://www.qilates.co.il/": ["qilates", "קילטס"],
    "https://ultimaschool.co.il/": ["ultima", "אולטימה"],
    "https://experis.co.il/": ["experis", "אקספריס"],
    "https://manpower.co.il/": ["manpower", "מנפאוור"],
    "https://manpowergroup.co.il/": ["manpowergroup", "מנפאוור גרופ"],
    "https://cheryisrael.co.il/": ["chery", "צ'רי", "שרי"],
    "https://deasy.co.il/": ["deasy", "דיזי"],
    "https://leumit.co.il/": ["leumit", "לאומית"],
}

# GA4 Property IDs (where available)
GA4_PROPERTIES = {
    "midot": "479339840",
    "experis": "262885849",
    "manpower": "262885849",
    "chery": "467814419",
    "anbar": "467814419",
    "qilates": "467814419",
    "deasy": "467814419",
}

# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class ClientConfig:
    """Client configuration container"""
    name: str
    display_name: str
    domain: str
    gsc_property: str
    se_ranking_site_id: Optional[int]
    ga4_property_id: Optional[str]
    brand_terms: List[str]
    access_level: str  # 'full', 'partial', 'se_only'

    def to_dict(self) -> dict:
        return asdict(self)

@dataclass
class Credentials:
    """API credentials container"""
    gsc_credentials_path: str
    se_ranking_data_key: str
    se_ranking_project_key: str

    def to_dict(self) -> dict:
        return asdict(self)

# ============================================================================
# BASE AGENT CLASS
# ============================================================================

class BaseAgent:
    """
    Base class for all SEO/GEO agents.
    Provides shared utilities for credentials, client config, logging, and caching.
    """

    def __init__(self, client_name: str):
        """
        Initialize base agent with client configuration.

        Args:
            client_name: Client identifier (e.g., 'midot', 'experis')
        """
        self.client_name = client_name.lower().strip()
        self.client_config = self._load_client_config()
        self.credentials = self._get_credentials()
        self._ensure_cache_dir()
        self.logs: List[Dict[str, Any]] = []

    def _load_client_config(self) -> ClientConfig:
        """Load client configuration from mappings."""
        # Get GSC property
        gsc_property = PROPERTY_MAP.get(self.client_name)
        if not gsc_property:
            raise ValueError(f"Unknown client: {self.client_name}. Available: {list(PROPERTY_MAP.keys())}")

        # Extract domain from GSC property
        domain = gsc_property.replace("https://", "").replace("http://", "").rstrip("/")
        if domain.startswith("www."):
            domain_key = domain[4:]
        else:
            domain_key = domain

        # Get SE Ranking project
        se_project = SE_RANKING_PROJECTS.get(domain_key) or SE_RANKING_PROJECTS.get(domain)
        se_ranking_id = se_project["id"] if se_project else None

        # Get GA4 property
        ga4_id = GA4_PROPERTIES.get(self.client_name)

        # Get brand terms
        brand_terms = BRAND_KEYWORDS_MAP.get(gsc_property, [])

        # Determine access level
        if ga4_id and se_ranking_id:
            access_level = "full"
        elif se_ranking_id:
            access_level = "partial"
        else:
            access_level = "gsc_only"

        # Generate display name
        display_name = self.client_name.replace("-", " ").replace("_", " ").title()

        return ClientConfig(
            name=self.client_name,
            display_name=display_name,
            domain=domain,
            gsc_property=gsc_property,
            se_ranking_site_id=se_ranking_id,
            ga4_property_id=ga4_id,
            brand_terms=brand_terms,
            access_level=access_level
        )

    def _get_credentials(self) -> Credentials:
        """Get API credentials."""
        return Credentials(
            gsc_credentials_path=GSC_CREDENTIALS_PATH,
            se_ranking_data_key=SE_RANKING_DATA_API_KEY,
            se_ranking_project_key=SE_RANKING_PROJECT_API_KEY
        )

    def _ensure_cache_dir(self):
        """Ensure cache directory exists."""
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    def log(self, message: str, level: str = "INFO"):
        """
        Log a message with timestamp.

        Args:
            message: Log message
            level: Log level (INFO, WARNING, ERROR, DEBUG)
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "level": level,
            "agent": self.__class__.__name__,
            "client": self.client_name,
            "message": message
        }
        self.logs.append(entry)

        # Print to console with color
        colors = {
            "INFO": "\033[92m",     # Green
            "WARNING": "\033[93m",  # Yellow
            "ERROR": "\033[91m",    # Red
            "DEBUG": "\033[94m",    # Blue
        }
        reset = "\033[0m"
        color = colors.get(level, "")
        print(f"{color}[{level}] {self.__class__.__name__}: {message}{reset}")

    def _cache_key(self, *args) -> str:
        """Generate cache key from arguments."""
        key_str = f"{self.client_name}:{':'.join(str(a) for a in args)}"
        return hashlib.md5(key_str.encode()).hexdigest()

    def cache_result(self, key: str, data: dict):
        """
        Cache result to file.

        Args:
            key: Cache key
            data: Data to cache
        """
        cache_file = CACHE_DIR / f"{key}.json"
        cache_data = {
            "timestamp": datetime.now().isoformat(),
            "ttl_hours": CACHE_TTL_HOURS,
            "data": data
        }
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, ensure_ascii=False, indent=2)
        self.log(f"Cached result: {key}", "DEBUG")

    def get_cached(self, key: str) -> Optional[dict]:
        """
        Get cached result if valid.

        Args:
            key: Cache key

        Returns:
            Cached data or None if expired/missing
        """
        cache_file = CACHE_DIR / f"{key}.json"
        if not cache_file.exists():
            return None

        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)

            cached_time = datetime.fromisoformat(cache_data["timestamp"])
            ttl = timedelta(hours=cache_data.get("ttl_hours", CACHE_TTL_HOURS))

            if datetime.now() - cached_time < ttl:
                self.log(f"Cache hit: {key}", "DEBUG")
                return cache_data["data"]
            else:
                self.log(f"Cache expired: {key}", "DEBUG")
                return None
        except (json.JSONDecodeError, KeyError):
            return None

    def clear_cache(self):
        """Clear all cached data for this client."""
        for cache_file in CACHE_DIR.glob(f"*{self.client_name}*.json"):
            cache_file.unlink()
        self.log("Cache cleared", "INFO")

    def get_logs(self) -> List[Dict[str, Any]]:
        """Get all log entries."""
        return self.logs

    def export_logs(self, output_path: str):
        """Export logs to JSON file."""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.logs, f, ensure_ascii=False, indent=2)
        self.log(f"Logs exported to {output_path}", "INFO")

    @staticmethod
    def list_clients() -> List[str]:
        """List all available client names."""
        return sorted(set(PROPERTY_MAP.keys()))

    @staticmethod
    def get_client_info(client_name: str) -> dict:
        """Get basic info about a client."""
        gsc_property = PROPERTY_MAP.get(client_name.lower())
        if not gsc_property:
            return {"error": f"Unknown client: {client_name}"}

        domain = gsc_property.replace("https://", "").replace("http://", "").rstrip("/")
        if domain.startswith("www."):
            domain_key = domain[4:]
        else:
            domain_key = domain

        se_project = SE_RANKING_PROJECTS.get(domain_key) or SE_RANKING_PROJECTS.get(domain)

        return {
            "name": client_name,
            "gsc_property": gsc_property,
            "domain": domain,
            "se_ranking_id": se_project["id"] if se_project else None,
            "keywords_tracked": se_project["keywords"] if se_project else 0,
            "ga4_property": GA4_PROPERTIES.get(client_name),
            "brand_terms": BRAND_KEYWORDS_MAP.get(gsc_property, [])
        }


# ============================================================================
# CLI INTERFACE
# ============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="SEO Agent Base - List clients and configuration")
    parser.add_argument("--list", action="store_true", help="List all clients")
    parser.add_argument("--info", type=str, help="Get info for specific client")

    args = parser.parse_args()

    if args.list:
        print("\n📋 Available Clients:")
        print("=" * 50)
        for client in BaseAgent.list_clients():
            info = BaseAgent.get_client_info(client)
            status = "🟢" if info.get("ga4_property") else "🟡" if info.get("se_ranking_id") else "🔴"
            print(f"  {status} {client}: {info.get('domain', 'N/A')}")
        print()

    elif args.info:
        info = BaseAgent.get_client_info(args.info)
        print(f"\n📊 Client Info: {args.info}")
        print("=" * 50)
        print(json.dumps(info, indent=2, ensure_ascii=False))
        print()
    else:
        parser.print_help()
