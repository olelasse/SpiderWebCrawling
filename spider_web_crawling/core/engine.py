import asyncio
import httpx
from urllib.parse import urlparse
from spider_web_crawling.config.settings import CrawlConfig
from spider_web_crawling.core.state_manager import StateManager
from spider_web_crawling.core.parser import Parser

class CrawlEngine:
    def __init__(self, config: CrawlConfig):
        self.config = config
        self.state = StateManager(config.state_file)
        self.semaphore = asyncio.Semaphore(10)  # Max 10 connections at once
        self.client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)
        self.shutdown_event = asyncio.Event()
        self.domain = config.get_domain()

    def is_valid_url(self, url: str) -> bool:
        parsed = urlparse(url)
        if not self.config.follow_subdomains and parsed.netloc != self.domain:
            return False
        # Very simple check agains external domains if strict
        if not parsed.netloc.endswith(self.domain):
            return False
        return True

    async def start(self):
        loaded = await self.state.load_state()
        if not loaded:
            self.state.queue.append({"url": self.config.start_url, "depth": 0})
        
        print(f"[*] Starting crawl of {self.config.start_url}")
        print(f"[*] Mode: {self.config.mode} | Max Depth: {self.config.max_depth}")
        print(f"[*] Queue size at start: {len(self.state.queue)}")
        
        workers = [asyncio.create_task(self._worker(i)) for i in range(5)]
        
        try:
            # Wait for either workes are finished, or shutdown event is triggered
            await asyncio.gather(*workers)
        except asyncio.CancelledError:
            print("\n[!] Received stopping signal. Stopping workers...")
            self.shutdown_event.set()
        finally:
            await self.client.aclose()
            await self.state.save_state()
            print(f"[*] State saved to {self.config.state_file}. Finished.")

    async def _worker(self, worker_id: int):
        while not self.shutdown_event.is_set():
            if not self.state.queue:
                await asyncio.sleep(0.5)
                # Finish worker if all is finished
                if not self.state.queue:
                    break
                continue

            # Check pause threshold
            if len(self.state.queue) > self.config.pause_threshold:
                print(f"[WARNING] Queue limit reached ({self.config.pause_threshold}). Aborting...")
                self.shutdown_event.set()
                break

            # Atomic pop from list
            task = self.state.queue.pop(0)
            url, depth = task["url"], task["depth"]

            if url in self.state.visited or depth > self.config.max_depth:
                continue
            
            # Check if it's a Quick Scan
            if self.config.mode == "quick" and depth > 1:
                continue

            self.state.visited.add(url)
            await self._process_url(url, depth)
            
            # Rate limiting
            await asyncio.sleep(1.0 / self.config.rate_limit_hz)

            if len(self.state.visited) % 50 == 0:
                print(f"Progres: Visited: {len(self.state.visited)}, In queue: {len(self.state.queue)}")

    async def _process_url(self, url: str, depth: int):
        retries = 3
        backoff = 2

        for attempt in range(retries):
            if self.shutdown_event.is_set():
                break
                
            try:
                async with self.semaphore:
                    response = await self.client.get(url)
                    
                if response.status_code in (429, 503):
                    print(f"[RATE LIMIT] {response.status_code} on {url}. Waiting {backoff}s...")
                    await asyncio.sleep(backoff)
                    backoff *= 2
                    continue
                
                # Register sucsess
                content_type = response.headers.get("content-type", "")
                self.state.results.append({
                    "url": url, 
                    "status": response.status_code,
                    "type": content_type,
                    "depth": depth
                })

                # If it's HTML, parse and find more links
                if "text/html" in content_type:
                    links = Parser.extract_links(response.text, url)
                    for link in links:
                        if self.is_valid_url(link) and link not in self.state.visited:
                            # Check if duplicate in queue (a bit slow for O(N), but safe in start)
                            if not any(q["url"] == link for q in self.state.queue):
                                self.state.queue.append({"url": link, "depth": depth + 1})

                break # Sucsess, break retry-loop

            except httpx.RequestError as e:
                if attempt == retries - 1:
                    self.state.errors.append({"url": url, "error": str(e), "type": "network"})
                await asyncio.sleep(1)