from pydantic import BaseModel, HttpUrl
from typing import List, Optional

class CrawlConfig(BaseModel):
    start_url: str
    mode: str = "deep"  # "quick" or "deep"
    max_depth: int = 3
    max_requests: int = 1000
    rate_limit_hz: float = 5.0
    respect_robots_txt: bool = True
    follow_subdomains: bool = False
    allowed_file_types: List[str] = [".html", ".htm", ".php", ".pdf", ".png", ".jpg"]
    state_file: str = "crawl_state.json"
    pause_threshold: int = 5000

    def get_domain(self) -> str:
        from urllib.parse import urlparse
        return urlparse(self.start_url).netloc