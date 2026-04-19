import typer
import asyncio
from urllib.parse import urlparse
from spider_web_crawling.config.settings import CrawlConfig
from spider_web_crawling.core.engine import CrawlEngine
from spider_web_crawling.reporters.html_builder import HTMLReporter

#Endre språk
app = typer.Typer(help="SpiderWebCrawling - Profesjonell Web Crawler")

def get_safe_filename(url: str) -> str:
    domain = urlparse(url).netloc
    return f"state_{domain.replace('.', '_')}.json"

@app.command()
def start(
    url: str, 
    mode: str = typer.Option("deep", help="'quick' eller 'deep' scan"),
    max_depth: int = typer.Option(3, help="Maksimal rekursiv dybde"),
    rate_limit: float = typer.Option(5.0, help="Maks requests per sekund per worker")
):
    """Start en ny crawl fra en gitt URL."""
    state_file = get_safe_filename(url)
    config = CrawlConfig(
        start_url=url, 
        mode=mode, 
        max_depth=max_depth,
        rate_limit_hz=rate_limit,
        state_file=state_file
    )
    
    engine = CrawlEngine(config)
    
    loop = asyncio.get_event_loop()
    main_task = loop.create_task(engine.start())
    
    try:
        loop.run_until_complete(main_task)
    except KeyboardInterrupt:
        # Fanges opp hvis CTRL+C trykkes hardt
        main_task.cancel()
        loop.run_until_complete(main_task)
    
    # Generer rapport automatisk ved slutt
    HTMLReporter.generate_report(state_file, f"report_{get_safe_filename(url).replace('.json', '.html')}")

@app.command()
def resume(state_file: str):
    """Gjenoppta en tidligere avbrutt crawl."""
    import json
    try:
        with open(state_file, 'r') as f:
            data = json.load(f)
            # Finn første url i visited eller queue for å gjenoppbygge config
            start_url = "https://placeholder.com"
            if data.get("visited"): start_url = data["visited"][0]
            elif data.get("queue"): start_url = data["queue"][0]["url"]
    except Exception:
        print("[FEIL] Ugyldig state fil.")
        return

    config = CrawlConfig(start_url=start_url, state_file=state_file)
    engine = CrawlEngine(config)
    
    loop = asyncio.get_event_loop()
    main_task = loop.create_task(engine.start())
    
    try:
        loop.run_until_complete(main_task)
    except KeyboardInterrupt:
        main_task.cancel()
        loop.run_until_complete(main_task)

@app.command()
def report(state_file: str):
    """Generer HTML-rapport fra en state-fil."""
    HTMLReporter.generate_report(state_file)

if __name__ == "__main__":
    app()