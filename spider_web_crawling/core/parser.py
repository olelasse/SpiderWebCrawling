from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, urldefrag
from typing import List

class Parser:
    @staticmethod
    def normalize_url(base_url: str, href: str) -> str:
        # Make relative links absolute
        full_url = urljoin(base_url, href)
        # Remove ancher-tags (in ex #section1) to avoid duplicates
        full_url, _ = urldefrag(full_url)
        return full_url

    @staticmethod
    def extract_links(html: str, base_url: str) -> List[str]:
        soup = BeautifulSoup(html, 'lxml')
        links = set()
        
        # get <a> tags
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            if href.startswith(('http', 'https', '/')):
                links.add(Parser.normalize_url(base_url, href))
                
        # Get satic files (images, documents) if wanted
        for img_tag in soup.find_all('img', src=True):
            links.add(Parser.normalize_url(base_url, img_tag['src']))
            
        return list(links)