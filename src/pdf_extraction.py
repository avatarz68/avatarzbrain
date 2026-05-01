"""
AVATARZBRAIN - PDF Extraction
Erweiterte PDF-Extraktion mit marker-pdf und PyMuPDF
"""

import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

try:
    import marker
    MARKER_AVAILABLE = True
except ImportError:
    MARKER_AVAILABLE = False

from utils import Config, Logger, sanitize_filename


class PDFExtractor:
    """PDF Extractor mit mehreren Backends"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.quality = config.get('research.pdf.quality', 'high')
        self.ocr = config.get('research.pdf.ocr', True)

        # Backend auswählen
        if MARKER_AVAILABLE and self.quality == 'high':
            self.backend = 'marker'
            self.logger.info("Verwende marker-pdf Backend")
        elif PYMUPDF_AVAILABLE:
            self.backend = 'pymupdf'
            self.logger.info("Verwende PyMuPDF Backend")
        else:
            self.backend = 'none'
            self.logger.warning("Kein PDF-Backend verfügbar")

    def extract_pdf(self, pdf_path: Path) -> Optional[Dict[str, Any]]:
        """
        Extrahiere Content aus PDF

        Args:
            pdf_path: Pfad zur PDF-Datei

        Returns:
            Dictionary mit extrahiertem Content
        """
        self.logger.info(f"Extrahiere PDF: {pdf_path}")

        if not pdf_path.exists():
            self.logger.error(f"PDF existiert nicht: {pdf_path}")
            return None

        # Backend auswählen
        if self.backend == 'marker':
            return self._extract_with_marker(pdf_path)
        elif self.backend == 'pymupdf':
            return self._extract_with_pymupdf(pdf_path)
        else:
            self.logger.error("Kein PDF-Backend verfügbar")
            return None

    def _extract_with_marker(self, pdf_path: Path) -> Optional[Dict[str, Any]]:
        """Extrahiere mit marker-pdf"""
        try:
            from marker.convert import convert_single_pdf

            # Konvertiere zu Markdown
            markdown_text, images, out_meta = convert_single_pdf(
                str(pdf_path),
                model_list=None,
                batch_multiplier=2,
                max_pages=None,
                ocr_all=self.ocr
            )

            # Metadaten extrahieren
            metadata = {
                'title': out_meta.get('title', pdf_path.stem),
                'author': out_meta.get('author', ''),
                'pages': out_meta.get('pages', 0),
                'language': out_meta.get('language', 'unknown')
            }

            return {
                'path': str(pdf_path),
                'title': metadata['title'],
                'author': metadata['author'],
                'content': markdown_text,
                'markdown': markdown_text,
                'pages': metadata['pages'],
                'metadata': metadata,
                'extracted_at': datetime.now().isoformat(),
                'source': 'marker-pdf'
            }

        except Exception as e:
            self.logger.error(f"marker-pdf Fehler: {e}")
            # Fallback zu PyMuPDF
            if PYMUPDF_AVAILABLE:
                return self._extract_with_pymupdf(pdf_path)
            return None

    def _extract_with_pymupdf(self, pdf_path: Path) -> Optional[Dict[str, Any]]:
        """Extrahiere mit PyMuPDF"""
        try:
            # PDF öffnen
            doc = fitz.open(str(pdf_path))

            # Metadaten
            metadata = doc.metadata

            # Text extrahieren
            text_content = []
            for page_num, page in enumerate(doc):
                # Text extrahieren
                text = page.get_text()

                # Strukturierung
                if text.strip():
                    # Seitenzahl hinzufügen
                    text_content.append(f"\n--- Seite {page_num + 1} ---\n")
                    text_content.append(text)

            # Zusammenfügen
            full_text = '\n'.join(text_content)

            # Zu Markdown konvertieren
            markdown = self._text_to_markdown(full_text, metadata)

            doc.close()

            return {
                'path': str(pdf_path),
                'title': metadata.get('title', pdf_path.stem),
                'author': metadata.get('author', ''),
                'content': full_text,
                'markdown': markdown,
                'pages': len(doc),
                'metadata': metadata,
                'extracted_at': datetime.now().isoformat(),
                'source': 'pymupdf'
            }

        except Exception as e:
            self.logger.error(f"PyMuPDF Fehler: {e}")
            return None

    def _text_to_markdown(self, text: str, metadata: Dict[str, Any]) -> str:
        """Konvertiere extrahierten Text zu Markdown"""
        # Titel
        title = metadata.get('title', 'Dokument')
        markdown = f"# {title}\n\n"

        # Metadaten
        if metadata.get('author'):
            markdown += f"**Autor:** {metadata['author']}\n\n"
        if metadata.get('subject'):
            markdown += f"**Thema:** {metadata['subject']}\n\n"

        # Trenner
        markdown += "---\n\n"

        # Text bereinigen und strukturieren
        lines = text.split('\n')
        in_code_block = False

        for line in lines:
            line = line.strip()

            # Leere Zeilen überspringen
            if not line:
                continue

            # Code-Blocks
            if line.startswith('```'):
                in_code_block = not in_code_block
                markdown += line + '\n'
                continue

            if in_code_block:
                markdown += line + '\n'
                continue

            # Überschriften erkennen (große Wörter, oft in Caps)
            if line.isupper() and len(line) < 100:
                markdown += f"## {line}\n\n"
            # Nummerierte Listen
            elif re.match(r'^\d+\.\s+', line):
                markdown += line + '\n'
            # Aufzählungslisten
            elif line.startswith(('-', '•', '*')):
                markdown += line + '\n'
            # Normaler Text
            else:
                markdown += line + '\n'

        return markdown

    def extract_multiple(self, pdf_paths: List[Path]) -> List[Dict[str, Any]]:
        """
        Extrahiere mehrere PDFs

        Args:
            pdf_paths: Liste der PDF-Pfade

        Returns:
            Liste der extrahierten Contents
        """
        self.logger.info(f"Extrahiere {len(pdf_paths)} PDFs")

        results = []
        for pdf_path in pdf_paths:
            result = self.extract_pdf(pdf_path)
            if result:
                results.append(result)

        self.logger.info(f"{len(results)} PDFs erfolgreich extrahiert")
        return results

    def save_results(self, results: List[Dict[str, Any]], output_dir: Path) -> List[Path]:
        """
        Speichere Extraktions-Ergebnisse

        Args:
            results: Liste der Ergebnisse
            output_dir: Ausgabeverzeichnis

        Returns:
            Liste der gespeicherten Dateien
        """
        self.logger.info(f"Speichere {len(results)} PDF-Ergebnisse")

        output_dir.mkdir(parents=True, exist_ok=True)
        saved_files = []

        for result in results:
            # Dateiname erstellen
            filename = sanitize_filename(result.get('title', Path(result['path']).stem))
            filepath = output_dir / f"{filename}.json"

            # Als JSON speichern
            import json
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)

            saved_files.append(filepath)

            # Auch als Markdown speichern
            if 'markdown' in result:
                md_filepath = output_dir / f"{filename}.md"
                md_content = result['markdown']

                md_filepath.write_text(md_content, encoding='utf-8')
                saved_files.append(md_filepath)

        self.logger.info(f"{len(saved_files)} Dateien gespeichert")
        return saved_files


class DocumentProcessor:
    """Verarbeitet verschiedene Dokumenttypen"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.pdf_extractor = PDFExtractor(config, logger)

    def process_document(self, doc_path: Path) -> Optional[Dict[str, Any]]:
        """
        Verarbeite ein Dokument (automatische Erkennung des Typs)

        Args:
            doc_path: Pfad zum Dokument

        Returns:
            Dictionary mit extrahiertem Content
        """
        self.logger.info(f"Verarbeite Dokument: {doc_path}")

        if not doc_path.exists():
            self.logger.error(f"Dokument existiert nicht: {doc_path}")
            return None

        # Dateityp erkennen
        suffix = doc_path.suffix.lower()

        if suffix == '.pdf':
            return self.pdf_extractor.extract_pdf(doc_path)
        elif suffix in ['.txt', '.md']:
            return self._extract_text_file(doc_path)
        elif suffix in ['.html', '.htm']:
            return self._extract_html_file(doc_path)
        else:
            self.logger.warning(f"Unbekannter Dateityp: {suffix}")
            return None

    def _extract_text_file(self, text_path: Path) -> Optional[Dict[str, Any]]:
        """Extrahiere Text-Datei"""
        try:
            content = text_path.read_text(encoding='utf-8')

            return {
                'path': str(text_path),
                'title': text_path.stem,
                'content': content,
                'markdown': content,
                'metadata': {},
                'extracted_at': datetime.now().isoformat(),
                'source': 'text-file'
            }

        except Exception as e:
            self.logger.error(f"Text-Datei Fehler: {e}")
            return None

    def _extract_html_file(self, html_path: Path) -> Optional[Dict[str, Any]]:
        """Extrahiere HTML-Datei"""
        try:
            from bs4 import BeautifulSoup
            import html2text

            # HTML lesen
            html_content = html_path.read_text(encoding='utf-8')

            # Parsen
            soup = BeautifulSoup(html_content, 'html.parser')

            # Titel extrahieren
            title = soup.find('title')
            title_text = title.get_text().strip() if title else html_path.stem

            # Zu Markdown konvertieren
            converter = html2text.HTML2Text()
            converter.ignore_links = False
            converter.ignore_images = False
            converter.body_width = 0
            markdown = converter.handle(html_content)

            return {
                'path': str(html_path),
                'title': title_text,
                'content': markdown,
                'markdown': markdown,
                'metadata': {},
                'extracted_at': datetime.now().isoformat(),
                'source': 'html-file'
            }

        except Exception as e:
            self.logger.error(f"HTML-Datei Fehler: {e}")
            return None

    def process_multiple(self, doc_paths: List[Path]) -> List[Dict[str, Any]]:
        """Verarbeite mehrere Dokumente"""
        results = []
        for doc_path in doc_paths:
            result = self.process_document(doc_path)
            if result:
                results.append(result)
        return results
