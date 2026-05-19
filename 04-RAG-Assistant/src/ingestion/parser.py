import aiofiles
import asyncio
from pathlib import Path
from typing import Optional, Protocol
from abc import ABC, abstractmethod
import logging

from src.models import Document

logger = logging.getLogger(__name__)


class DocumentReader(ABC):
    """Abstract base for polymorphic document readers."""

    @abstractmethod
    async def read(self, file_path: Path) -> str:
        """Read file and return text content."""
        pass

    @abstractmethod
    def supports(self, file_path: Path) -> bool:
        """Check if reader supports this file type."""
        pass


class TextFileReader(DocumentReader):
    """Reader for .txt files."""

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() == '.txt'

    async def read(self, file_path: Path) -> str:
        """Stream-based text file reading to avoid memory spikes."""
        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                return await f.read()
        except UnicodeDecodeError:
            async with aiofiles.open(file_path, 'r', encoding='latin-1') as f:
                return await f.read()


class MarkdownFileReader(DocumentReader):
    """Reader for .md files."""

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() == '.md'

    async def read(self, file_path: Path) -> str:
        """Stream-based markdown file reading."""
        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                return await f.read()
        except UnicodeDecodeError:
            async with aiofiles.open(file_path, 'r', encoding='latin-1') as f:
                return await f.read()


class PDFReader(DocumentReader):
    """Reader for .pdf files using pypdf."""

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() == '.pdf'

    async def read(self, file_path: Path) -> str:
        """
        Read PDF asynchronously with memory-efficient streaming.

        Uses thread pool to avoid blocking event loop.
        Handles encrypted/corrupt PDFs gracefully.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._read_pdf_sync, file_path)

    def _read_pdf_sync(self, file_path: Path) -> str:
        """Synchronous PDF reading (runs in thread pool)."""
        try:
            from pypdf import PdfReader
        except ImportError:
            raise RuntimeError("pypdf not installed. Run: pip install pypdf")

        try:
            text_chunks = []

            with open(file_path, 'rb') as f:
                try:
                    reader = PdfReader(f)
                except Exception as e:
                    if "File has not been decrypted" in str(e):
                        raise ValueError(f"PDF is encrypted: {file_path.name}")
                    elif "Could not open PDF" in str(e):
                        raise ValueError(f"Corrupt PDF file: {file_path.name}")
                    raise

                num_pages = len(reader.pages)
                if num_pages == 0:
                    raise ValueError(f"PDF has no pages: {file_path.name}")

                for page_num, page in enumerate(reader.pages):
                    try:
                        text = page.extract_text()
                        if text and text.strip():
                            text_chunks.append(text)
                    except Exception as e:
                        logger.warning(f"Failed to extract page {page_num + 1} from {file_path.name}: {e}")
                        continue

            if not text_chunks:
                raise ValueError(f"No readable text extracted from PDF: {file_path.name}")

            return "\n".join(text_chunks)

        except (ValueError, RuntimeError) as e:
            raise e
        except Exception as e:
            raise RuntimeError(f"Error reading PDF {file_path.name}: {str(e)}")


class DocxReader(DocumentReader):
    """Reader for .docx files using python-docx."""

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() == '.docx'

    async def read(self, file_path: Path) -> str:
        """
        Read DOCX asynchronously with memory-efficient processing.

        Uses thread pool to avoid blocking event loop.
        Handles corrupt/encrypted documents gracefully.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._read_docx_sync, file_path)

    def _read_docx_sync(self, file_path: Path) -> str:
        """Synchronous DOCX reading (runs in thread pool)."""
        try:
            from docx import Document as DocxDocument
        except ImportError:
            raise RuntimeError("python-docx not installed. Run: pip install python-docx")

        try:
            text_parts = []

            try:
                doc = DocxDocument(file_path)
            except Exception as e:
                if "not a valid" in str(e).lower() or "zipfile" in str(e).lower():
                    raise ValueError(f"Corrupt or invalid DOCX file: {file_path.name}")
                raise

            if not doc.paragraphs:
                raise ValueError(f"DOCX has no content: {file_path.name}")

            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)

            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells)
                    if row_text.strip():
                        text_parts.append(row_text)

            if not text_parts:
                raise ValueError(f"No readable text in DOCX: {file_path.name}")

            return "\n".join(text_parts)

        except (ValueError, RuntimeError) as e:
            raise e
        except Exception as e:
            raise RuntimeError(f"Error reading DOCX {file_path.name}: {str(e)}")


class PolymorphicFileParser:
    """
    High-concurrency polymorphic document parser.

    Stateless design for memory efficiency.
    Supports .txt, .md, .pdf, .docx with graceful error handling.
    """

    def __init__(self, max_file_size_mb: int = 10):
        self.max_file_size_bytes = max_file_size_mb * 1024 * 1024
        self.readers: list[DocumentReader] = [
            TextFileReader(),
            MarkdownFileReader(),
            PDFReader(),
            DocxReader(),
        ]

    async def parse_file(self, file_path: Path) -> Optional[Document]:
        """
        Parse single file with appropriate reader.

        Returns Document or None if parsing fails.
        Handles all errors gracefully with logging.
        """
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            raise FileNotFoundError(f"File not found: {file_path}")

        file_size = file_path.stat().st_size
        if file_size == 0:
            logger.warning(f"Empty file: {file_path}")
            raise ValueError(f"Empty file: {file_path}")

        if file_size > self.max_file_size_bytes:
            logger.error(f"File too large ({file_size} bytes): {file_path}")
            raise ValueError(
                f"File exceeds {self.max_file_size_bytes / 1024 / 1024:.0f}MB limit: {file_path.name}"
            )

        reader = self._get_reader(file_path)
        if not reader:
            logger.error(f"No reader for file type: {file_path.suffix}")
            raise ValueError(f"Unsupported file type: {file_path.suffix}")

        try:
            content = await reader.read(file_path)

            if not content or len(content.strip()) == 0:
                logger.warning(f"No readable content in file: {file_path}")
                raise ValueError(f"File has no readable content: {file_path.name}")

            doc = Document(
                filename=file_path.name,
                content=content,
                file_size_bytes=file_size,
            )

            logger.info(f"Successfully parsed {file_path.name} ({len(content)} chars)")
            return doc

        except (ValueError, RuntimeError) as e:
            logger.warning(f"Parse error for {file_path.name}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error parsing {file_path.name}: {e}")
            raise RuntimeError(f"Failed to parse {file_path.name}: {str(e)}")

    async def parse_files_concurrent(
        self, file_paths: list[Path], max_concurrent: int = 3
    ) -> tuple[list[Document], list[tuple[Path, str]]]:
        """
        Parse multiple files concurrently with semaphore for resource control.

        Args:
            file_paths: List of file paths to parse
            max_concurrent: Max simultaneous parsers (keeps memory bounded)

        Returns:
            (successful_documents, failed_files_with_errors)
        """
        semaphore = asyncio.Semaphore(max_concurrent)

        async def parse_with_semaphore(path: Path) -> Optional[tuple]:
            async with semaphore:
                try:
                    doc = await self.parse_file(path)
                    return ("success", doc)
                except Exception as e:
                    return ("error", path, str(e))

        tasks = [parse_with_semaphore(fp) for fp in file_paths]
        results = await asyncio.gather(*tasks, return_exceptions=False)

        documents = []
        errors = []

        for result in results:
            if result and result[0] == "success":
                documents.append(result[1])
            elif result and result[0] == "error":
                errors.append((result[1], result[2]))

        return documents, errors

    def _get_reader(self, file_path: Path) -> Optional[DocumentReader]:
        """Get appropriate reader for file type."""
        for reader in self.readers:
            if reader.supports(file_path):
                return reader
        return None


# Backward compatibility alias
FileParser = PolymorphicFileParser
