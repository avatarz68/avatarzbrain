"""
AVATARZBRAIN - Firecrawl Integration
Web Scraping mit Firecrawl API
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

try:
    from firecrawl import FirecrawlApp
    FIRECRAWL_AVAILABLE = True
except ImportError:
    FIRECRAWL_AVAILABLE = False

from utils import Config, Logger, sanitize_filename


class FirecrawlScraper:
    """Firecrawl Web Scraper"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.api_key = config.get('api_keys.firecrawl', '')

        if not self.api_key:
            self.logger.warning("Firecrawl API Key nicht gefunden")
            self.api_key = os.environ.get('FIRECRAWL_API_KEY', '')

        if not self.api_key:
            self.logger.warning("Firecrawl wird ohne API Key im Demo-Modus ausgeführt")

        if FIRECRAWL_AVAILABLE and self.api_key:
            self.app = FirecrawlApp(api_key=self.api_key)
            self.enabled = True
        else:
            self.app = None
            self.enabled = False

    def scrape_url(self, url: str, formats: List[str] = None) -> Optional[Dict[str, Any]]:
        """
        Scrape eine URL mit Firecrawl

        Args:
            url: Die zu scrapende URL
            formats: Liste der gewünschten Formate (markdown, html, etc.)

        Returns:
            Dictionary mit extrahiertem Content
        """
        self.logger.info(f"Firecrawl: Scrape URL: {url}")

        if not self.enabled:
            self.logger.warning("Firecrawl nicht verfügbar, verwende Fallback")
            return self._fallback_scrape(url)

        try:
            # Formate festlegen
            if formats is None:
                formats = ['markdown']

            # Scrape durchführen
            params = {
                'formats': formats
            }

            result = self.app.scrape_url(url, params)

            # Ergebnis verarbeiten
            return {
                'url': url,
                'title': result.get('metadata', {}).get('title', url),
                'markdown': result.get('markdown', ''),
                'html': result.get('html', ''),
                'content': result.get('markdown', ''),
                'metadata': result.get('metadata', {}),
                'scraped_at': datetime.now().isoformat(),
                'source': 'firecrawl'
            }

        except Exception as e:
            self.logger.error(f"Firecrawl Fehler: {e}")
            return self._fallback_scrape(url)

    def scrape_multiple(self, urls: List[str]) -> List[Dict[str, Any]]:
        """
        Scrape mehrere URLs

        Args:
            urls: Liste der URLs

        Returns:
            Liste der extrahierten Contents
        """
        self.logger.info(f"Firecrawl: Scrape {len(urls)} URLs")

        results = []
        for url in urls:
            result = self.scrape_url(url)
            if result:
                results.append(result)

        self.logger.info(f"Firecrawl: {len(results)} URLs erfolgreich gescraped")
        return results

    def crawl_site(self, url: str, max_pages: int = 10) -> List[Dict[str, Any]]:
        """
        Crawl eine komplette Website

        Args:
            url: Start-URL
            max_pages: Maximale Anzahl an Seiten

        Returns:
            Liste der extrahierten Contents
        """
        self.logger.info(f"Firecrawl: Crawl Site: {url} (max {max_pages} pages)")

        if not self.enabled:
            self.logger.warning("Firecrawl nicht verfügbar für Crawl")
            return []

        try:
            # Crawl durchführen
            params = {
                'limit': max_pages,
                'scrapeOptions': {
                    'formats': ['markdown']
                }
            }

            crawl_result = self.app.crawl_url(url, params)

            # Ergebnisse verarbeiten
            results = []
            for item in crawl_result:
                results.append({
                    'url': item.get('url', ''),
                    'title': item.get('metadata', {}).get('title', ''),
                    'markdown': item.get('markdown', ''),
                    'content': item.get('markdown', ''),
                    'metadata': item.get('metadata', {}),
                    'scraped_at': datetime.now().isoformat(),
                    'source': 'firecrawl'
                })

            self.logger.info(f"Firecrawl: {len(results)} Seiten gecrawled")
            return results

        except Exception as e:
            self.logger.error(f"Firecrawl Crawl Fehler: {e}")
            return []

    def _fallback_scrape(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Fallback-Methode für Web Scraping ohne Firecrawl

        Args:
            url: Die zu scrapende URL

        Returns:
            Dictionary mit extrahiertem Content
        """
        self.logger.info(f"Verwende Fallback für: {url}")

        try:
            import requests
            from bs4 import BeautifulSoup
            import html2text

            # Request senden
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()

            # HTML parsen
            soup = BeautifulSoup(response.text, 'html.parser')

            # Titel extrahieren
            title = soup.find('title')
            title_text = title.get_text().strip() if title else url

            # Zu Markdown konvertieren
            converter = html2text.HTML2Text()
            converter.ignore_links = False
            converter.ignore_images = False
            converter.body_width = 0
            markdown = converter.handle(response.text)

            return {
                'url': url,
                'title': title_text,
                'markdown': markdown,
                'html': response.text,
                'content': markdown,
                'metadata': {},
                'scraped_at': datetime.now().isoformat(),
                'source': 'fallback'
            }

        except Exception as e:
            self.logger.error(f"Fallback Scraping Fehler: {e}")
            return None

    def save_results(self, results: List[Dict[str, Any]], output_dir: Path) -> List[Path]:
        """
        Speichere Scraping-Ergebnisse

        Args:
            results: Liste der Ergebnisse
            output_dir: Ausgabeverzeichnis

        Returns:
            Liste der gespeicherten Dateien
        """
        self.logger.info(f"Speichere {len(results)} Ergebnisse")

        output_dir.mkdir(parents=True, exist_ok=True)
        saved_files = []

        for i, result in enumerate(results):
            # Dateiname erstellen
            filename = sanitize_filename(result.get('title', f'source_{i}'))
            filepath = output_dir / f"{filename}.json"

            # Speichern
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)

            saved_files.append(filepath)

            # Auch als Markdown speichern
            if 'markdown' in result:
                md_filepath = output_dir / f"{filename}.md"
                md_content = f"# {result['title']}\n\n"
                md_content += f"Quelle: {result['url']}\n\n"
                md_content += f"Scraped: {result['scraped_at']}\n\n"
                md_content += "---\n\n"
                md_content += result['markdown']

                md_filepath.write_text(md_content, encoding='utf-8')
                saved_files.append(md_filepath)

        self.logger.info(f"{len(saved_files)} Dateien gespeichert")
        return saved_files


class JinaReaderScraper:
    """Jina.ai Reader Scraper (einfache Alternative)"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger

    def scrape_url(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Scrape eine URL mit Jina.ai Reader

        Args:
            url: Die zu scrapende URL

        Returns:
            Dictionary mit extrahiertem Content
        """
        self.logger.info(f"Jina Reader: Scrape URL: {url}")

        try:
            import requests

            # Jina.ai Reader API
            jina_url = f"https://r.jina.ai/{url}"

            response = requests.get(jina_url, timeout=30)
            response.raise_for_status()

            markdown = response.text

            # Titel aus erster Zeile extrahieren
            lines = markdown.split('\n')
            title = lines[0].replace('#', '').strip() if lines else url

            return {
                'url': url,
                'title': title,
                'markdown': markdown,
                'content': markdown,
                'scraped_at': datetime.now().isoformat(),
                'source': 'jina-reader'
            }

        except Exception as e:
            self.logger.error(f"Jina Reader Fehler: {e}")
            return None

    def scrape_multiple(self, urls: List[str]) -> List[Dict[str, Any]]:
        """Scrape mehrere URLs"""
        results = []
        for url in urls:
            result = self.scrape_url(url)
            if result:
                results.append(result)
        return results
