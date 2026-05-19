import pytest
from pathlib import Path
from src.ingestion.parser import (
    PolymorphicFileParser,
    TextFileReader,
    MarkdownFileReader,
    PDFReader,
    DocxReader,
)


class TestFileReaders:
    def test_text_file_reader_supports(self):
        reader = TextFileReader()
        assert reader.supports(Path("test.txt"))
        assert not reader.supports(Path("test.md"))
        assert not reader.supports(Path("test.pdf"))

    def test_markdown_reader_supports(self):
        reader = MarkdownFileReader()
        assert reader.supports(Path("test.md"))
        assert not reader.supports(Path("test.txt"))

    def test_pdf_reader_supports(self):
        reader = PDFReader()
        assert reader.supports(Path("test.pdf"))
        assert reader.supports(Path("TEST.PDF"))
        assert not reader.supports(Path("test.txt"))

    def test_docx_reader_supports(self):
        reader = DocxReader()
        assert reader.supports(Path("test.docx"))
        assert reader.supports(Path("TEST.DOCX"))
        assert not reader.supports(Path("test.pdf"))


class TestPolymorphicFileParser:
    def test_parser_initialization(self):
        parser = PolymorphicFileParser(max_file_size_mb=10)
        assert parser.max_file_size_bytes == 10 * 1024 * 1024
        assert len(parser.readers) == 4

    def test_get_reader_for_txt(self):
        parser = PolymorphicFileParser()
        reader = parser._get_reader(Path("test.txt"))
        assert isinstance(reader, TextFileReader)

    def test_get_reader_for_md(self):
        parser = PolymorphicFileParser()
        reader = parser._get_reader(Path("test.md"))
        assert isinstance(reader, MarkdownFileReader)

    def test_get_reader_for_pdf(self):
        parser = PolymorphicFileParser()
        reader = parser._get_reader(Path("test.pdf"))
        assert isinstance(reader, PDFReader)

    def test_get_reader_for_docx(self):
        parser = PolymorphicFileParser()
        reader = parser._get_reader(Path("test.docx"))
        assert isinstance(reader, DocxReader)

    def test_get_reader_unsupported_type(self):
        parser = PolymorphicFileParser()
        reader = parser._get_reader(Path("test.xyz"))
        assert reader is None

    @pytest.mark.asyncio
    async def test_parse_nonexistent_file(self):
        parser = PolymorphicFileParser()
        with pytest.raises(FileNotFoundError):
            await parser.parse_file(Path("nonexistent.txt"))

    @pytest.mark.asyncio
    async def test_parse_txt_file(self):
        fixture_path = Path("tests/fixtures/sample.txt")
        parser = PolymorphicFileParser()
        doc = await parser.parse_file(fixture_path)

        assert doc is not None
        assert doc.filename == "sample.txt"
        assert len(doc.content) > 0
        assert doc.file_size_bytes > 0

    @pytest.mark.asyncio
    async def test_parse_md_file(self):
        fixture_path = Path("tests/fixtures/sample.md")
        parser = PolymorphicFileParser()
        doc = await parser.parse_file(fixture_path)

        assert doc is not None
        assert doc.filename == "sample.md"
        assert "Machine Learning" in doc.content

    @pytest.mark.asyncio
    async def test_parse_unsupported_type(self):
        parser = PolymorphicFileParser()
        with pytest.raises(FileNotFoundError):
            await parser.parse_file(Path("test.xyz"))

    @pytest.mark.asyncio
    async def test_file_size_limit(self):
        parser = PolymorphicFileParser(max_file_size_mb=1)
        fixture_path = Path("tests/fixtures/sample.txt")
        if fixture_path.stat().st_size > 1024 * 1024:
            with pytest.raises(ValueError):
                await parser.parse_file(fixture_path)

    @pytest.mark.asyncio
    async def test_concurrent_parsing(self):
        fixture_paths = [
            Path("tests/fixtures/sample.txt"),
            Path("tests/fixtures/sample.md"),
        ]

        parser = PolymorphicFileParser()
        docs, errors = await parser.parse_files_concurrent(fixture_paths)

        assert len(docs) == 2
        assert len(errors) == 0
        assert all(doc.content for doc in docs)
