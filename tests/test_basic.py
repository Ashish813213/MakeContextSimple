"""Basic tests for MakeContextSimple."""

import io
import pytest
from pathlib import Path

from makecontextsimple import (
    HTMLBuilder,
    HTMLConverter,
    HTMLResult,
    MakeContextSimple,
    ConversionError,
    UnsupportedFormatError,
)


class TestHTMLResult:
    """Tests for HTMLResult class."""
    
    def test_basic_creation(self):
        result = HTMLResult(html="<p>Hello</p>")
        assert result.html == "<p>Hello</p>"
        assert result.title is None
        assert result.metadata == {}
    
    def test_to_full_document(self):
        result = HTMLResult(html="<p>Hello</p>", title="Test")
        doc = result.to_full_document()
        assert "<!DOCTYPE html>" in doc
        assert "<title>Test</title>" in doc
        assert "<p>Hello</p>" in doc
    
    def test_to_llm_context(self):
        result = HTMLResult(html="<p>Hello</p>", metadata={"key": "value"})
        ctx = result.to_llm_context()
        assert "<html" in ctx
        assert "<p>Hello</p>" in ctx
        assert "key" in ctx


class TestHTMLBuilder:
    """Tests for HTMLBuilder utility class."""
    
    def test_heading(self):
        html = HTMLBuilder.heading("Title", level=1)
        assert html == "<h1>Title</h1>"
    
    def test_paragraph(self):
        html = HTMLBuilder.paragraph("Text")
        assert html == "<p>Text</p>"
    
    def test_table(self):
        rows = [["Name", "Age"], ["Alice", "30"]]
        html = HTMLBuilder.table(rows)
        assert "<table>" in html
        assert "<th>Name</th>" in html
        assert "<td>Alice</td>" in html
    
    def test_list(self):
        items = ["Item 1", "Item 2"]
        html = HTMLBuilder.list(items)
        assert "<ul>" in html
        assert "<li>Item 1</li>" in html


class TestMakeContextSimple:
    """Tests for main converter class."""
    
    def test_initialization(self):
        converter = MakeContextSimple()
        assert converter is not None
    
    def test_convert_text(self):
        converter = MakeContextSimple()
        text = b"Hello, World!"
        stream = io.BytesIO(text)
        result = converter.convert(stream, extension=".txt")
        assert result.html is not None
        assert result.source_type == "text"
    
    def test_convert_csv(self):
        converter = MakeContextSimple()
        csv_content = b"Name,Age\nAlice,30\nBob,25"
        stream = io.BytesIO(csv_content)
        result = converter.convert(stream, extension=".csv")
        assert result.html is not None
        assert "Alice" in result.html
    
    def test_convert_json(self):
        converter = MakeContextSimple()
        json_content = b'{"name": "Alice", "age": 30}'
        stream = io.BytesIO(json_content)
        result = converter.convert(stream, extension=".json")
        assert result.html is not None
    
    def test_convert_unknown_binary(self):
        # Binary content still gets converted by plain text fallback
        converter = MakeContextSimple()
        stream = io.BytesIO(b"\x00\x01\x02\x03")
        result = converter.convert(stream, mimetype="application/octet-stream")
        assert result.html is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
