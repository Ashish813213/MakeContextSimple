# MakeContextSimple

Convert documents to semantic HTML optimized for LLM context.

## Features

- Multi-format support: PDF, DOCX, PPTX, XLSX, CSV, JSON, XML, HTML, Markdown
- Token-efficient output (15-29% fewer tokens than Markdown)
- Semantic HTML for better LLM comprehension
- CLI and Python API
- Docker support

## Quick Start

### Using Docker

```bash
# Convert a file
docker run --rm -v /path/to/files:/data makecontextsimple document.pdf

# Save output
docker run --rm -v /path/to/files:/data makecontextsimple document.pdf -o /data/output.html

# LLM-optimized output
docker run --rm -v /path/to/files:/data makecontextsimple document.pdf --llm
```

### Using Python

```bash
pip install makecontextsimple
makecontextsimple document.pdf -o output.html
makecontextsimple document.pdf --llm  # Token-optimized
```

### Python API

```python
from makecontextsimple import MakeContextSimple

converter = MakeContextSimple()
result = converter.convert("document.pdf")
print(result.to_llm_context())
```

## Supported Formats

| Format | Extension |
|--------|-----------|
| PDF | .pdf |
| Word | .docx, .doc |
| PowerPoint | .pptx, .ppt |
| Excel | .xlsx, .xls |
| CSV | .csv, .tsv |
| JSON | .json |
| XML | .xml |
| HTML | .html, .htm |
| Markdown | .md |
| Text | .txt |

## Links

- [GitHub](https://github.com/makecontextsimple/makecontextsimple)
- [PyPI](https://pypi.org/project/makecontextsimple/)
- [Documentation](https://github.com/makecontextsimple/makecontextsimple#readme)
