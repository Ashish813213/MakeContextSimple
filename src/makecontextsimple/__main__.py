"""Command-line interface for MakeContextSimple."""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from . import __version__
from .core import MakeContextSimple
from .exceptions import ConversionError, MakeContextError, UnsupportedFormatError


# Color codes for terminal output
class Colors:
    HEADER = "\033[95m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"
    END = "\033[0m"

    @classmethod
    def disable(cls):
        """Disable color output."""
        for attr in dir(cls):
            if attr.isupper() and not attr.startswith("_"):
                setattr(cls, attr, "")


# Disable colors on Windows if not supported
if sys.platform == "win32":
    try:
        import os
        os.system("")  # Enable ANSI colors on Windows
    except Exception:
        Colors.disable()


def colorize(text: str, color: str) -> str:
    """Apply color to text."""
    return f"{color}{text}{Colors.END}"


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    parser = argparse.ArgumentParser(
        prog="makecontextsimple",
        description=colorize("Convert documents to semantic HTML optimized for LLM context", Colors.CYAN),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=colorize("""
Examples:
  %(prog)s document.pdf                          # Convert PDF to HTML
  %(prog)s document.pdf -o output.html           # Convert with custom output
  %(prog)s document.pdf --llm                    # Minimal HTML for LLM context
  %(prog)s https://example.com/page.html         # Convert URL content
  %(prog)s *.pdf -o output/                      # Batch convert multiple files
  %(prog)s input/ -o output/ -r                  # Recursive directory conversion
  %(prog)s info document.pdf                     # Show document metadata
  %(prog)s --list-formats                        # List supported formats
        """, Colors.BLUE),
    )
    
    # Main arguments
    parser.add_argument(
        "input",
        nargs="*",
        help="Input file(s), URL(s), or directory",
    )
    
    parser.add_argument(
        "-o", "--output",
        help="Output file or directory path",
    )
    
    parser.add_argument(
        "--llm",
        action="store_true",
        help="Output minimal HTML optimized for LLM context",
    )
    
    parser.add_argument(
        "--styles",
        help="Custom CSS styles file path",
    )
    
    parser.add_argument(
        "--no-metadata",
        action="store_true",
        help="Exclude metadata from output",
    )
    
    # Batch processing
    parser.add_argument(
        "-r", "--recursive",
        action="store_true",
        help="Process directories recursively",
    )
    
    parser.add_argument(
        "-e", "--extension",
        action="append",
        help="Filter by file extension (can be used multiple times)",
    )
    
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing output files",
    )
    
    # Info command
    parser.add_argument(
        "-i", "--info",
        action="store_true",
        help="Show document metadata without conversion",
    )
    
    # Output format options
    parser.add_argument(
        "--format",
        choices=["html", "llm", "json"],
        default="html",
        help="Output format (default: html)",
    )
    
    parser.add_argument(
        "--indent",
        type=int,
        default=2,
        help="JSON indentation level (default: 2)",
    )
    
    # General options
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output",
    )
    
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress non-error output",
    )
    
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output",
    )
    
    parser.add_argument(
        "--list-formats",
        action="store_true",
        help="List supported file formats",
    )
    
    parser.add_argument(
        "--plugins",
        action="store_true",
        help="Show available plugins",
    )
    
    return parser


def list_supported_formats() -> None:
    """List all supported file formats."""
    formats = {
        "Documents": {
            "PDF": [".pdf"],
            "Word": [".docx", ".doc"],
            "Markdown": [".md", ".markdown"],
        },
        "Office": {
            "PowerPoint": [".pptx", ".ppt"],
            "Excel": [".xlsx", ".xls"],
        },
        "Web": {
            "HTML": [".html", ".htm", ".xhtml"],
            "XML": [".xml", ".rss", ".atom"],
        },
        "Data": {
            "CSV": [".csv", ".tsv"],
            "JSON": [".json", ".jsonl"],
        },
        "Text": {
            "Plain Text": [".txt", ".log"],
            "Code": [".py", ".js", ".ts", ".java", ".c", ".cpp", ".go", ".rs"],
            "Config": [".yml", ".yaml", ".toml", ".ini", ".cfg"],
        },
        "Images": {
            "Images": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"],
        },
    }
    
    print(colorize("Supported File Formats:", Colors.HEADER))
    print(colorize("=" * 50, Colors.BLUE))
    
    for category, items in formats.items():
        print(f"\n{colorize(category, Colors.CYAN)}:")
        for format_name, extensions in items.items():
            ext_list = ", ".join(extensions)
            print(f"  {format_name:15} {ext_list}")


def get_output_path(
    input_path: Path,
    output: Optional[str],
    llm: bool = False,
    preserve_structure: bool = False,
    base_dir: Optional[Path] = None,
) -> Path:
    """Calculate output path for a given input."""
    suffix = "_llm" if llm else ""
    
    if output:
        out = Path(output)
        
        # If preserve_structure and base_dir is set, maintain directory structure
        if preserve_structure and base_dir and input_path.is_relative_to(base_dir):
            relative_path = input_path.relative_to(base_dir)
            # Create the subdirectory structure
            out = out / relative_path.parent
            out.mkdir(parents=True, exist_ok=True)
            # Return the file path in the subdirectory
            return out / f"{input_path.stem}{suffix}.html"
        
        if out.is_dir() or output.endswith(("/", "\\")):
            # Output is a directory, use input filename
            return out / f"{input_path.stem}{suffix}.html"
        return out
    
    # Default: same name in same directory
    return input_path.parent / f"{input_path.stem}{suffix}.html"


def collect_files(
    inputs: list[str],
    recursive: bool = False,
    extensions: Optional[list[str]] = None,
) -> list[Path]:
    """Collect all files from input paths."""
    files = []
    
    for input_str in inputs:
        path = Path(input_str)
        
        if path.is_file():
            if extensions:
                if path.suffix.lower() in extensions:
                    files.append(path)
            else:
                files.append(path)
        
        elif path.is_dir():
            if recursive:
                pattern = "**/*"
                for f in path.glob(pattern):
                    if f.is_file():
                        if extensions:
                            if f.suffix.lower() in extensions:
                                files.append(f)
                        else:
                            files.append(f)
            else:
                for f in path.iterdir():
                    if f.is_file():
                        if extensions:
                            if f.suffix.lower() in extensions:
                                files.append(f)
                        else:
                            files.append(f)
        
        elif input_str.startswith(("http://", "https://")):
            files.append(Path(input_str))
    
    return sorted(set(files))


def show_info(converter: MakeContextSimple, source: str, verbose: bool = False) -> int:
    """Show document metadata."""
    try:
        if source.startswith(("http://", "https://")):
            import requests
            response = requests.get(source, timeout=30)
            response.raise_for_status()
            result = converter.convert(response)
        else:
            path = Path(source)
            if not path.exists():
                print(colorize(f"Error: File not found: {source}", Colors.RED), file=sys.stderr)
                return 1
            result = converter.convert(path)
        
        # Output metadata as JSON
        info = {
            "source": source,
            "source_type": result.source_type,
            "title": result.title,
            "metadata": result.metadata,
            "html_length": len(result.html),
            "full_html_length": len(result.to_full_document()),
            "llm_html_length": len(result.to_llm_context()),
        }
        
        print(json.dumps(info, indent=2, default=str))
        return 0
    
    except Exception as e:
        print(colorize(f"Error: {e}", Colors.RED), file=sys.stderr)
        if verbose:
            import traceback
            traceback.print_exc()
        return 1


def convert_single(
    converter: MakeContextSimple,
    source: str,
    output_path: Optional[Path],
    llm: bool = False,
    styles: Optional[str] = None,
    no_metadata: bool = False,
    verbose: bool = False,
    quiet: bool = False,
) -> int:
    """Convert a single file."""
    try:
        # Convert
        if source.startswith(("http://", "https://")):
            import requests
            response = requests.get(source, timeout=30)
            response.raise_for_status()
            result = converter.convert(response)
        else:
            path = Path(source)
            if not path.exists():
                print(colorize(f"Error: File not found: {source}", Colors.RED), file=sys.stderr)
                return 1
            result = converter.convert(path)
        
        # Generate output
        if llm:
            output = result.to_llm_context(include_metadata=not no_metadata)
        else:
            output = result.to_full_document(styles=styles)
        
        # Write output
        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(output, encoding="utf-8")
            if not quiet:
                print(colorize(f"Converted:", Colors.GREEN), f"{source} -> {output_path}")
        else:
            print(output)
        
        return 0
    
    except UnsupportedFormatError as e:
        print(colorize(f"Error: {e}", Colors.RED), file=sys.stderr)
        if verbose:
            print(f"  MIME type: {e.mimetype}", file=sys.stderr)
            print(f"  Extension: {e.extension}", file=sys.stderr)
        return 1
    
    except ConversionError as e:
        print(colorize(f"Error: Conversion failed - {e}", Colors.RED), file=sys.stderr)
        if verbose and e.original_exception:
            print(f"  Original error: {e.original_exception}", file=sys.stderr)
        return 1
    
    except Exception as e:
        print(colorize(f"Error: {e}", Colors.RED), file=sys.stderr)
        if verbose:
            import traceback
            traceback.print_exc()
        return 1


def main(argv: Optional[list] = None) -> int:
    """Main entry point for CLI."""
    parser = create_parser()
    args = parser.parse_args(argv)
    
    # Disable colors if requested
    if args.no_color:
        Colors.disable()
    
    # Handle list formats command
    if args.list_formats:
        list_supported_formats()
        return 0
    
    # Handle plugins command
    if args.plugins:
        print(colorize("Plugins:", Colors.HEADER))
        print("No plugins installed.")
        print("\nTo install plugins, use:")
        print("  pip install makecontextsimple-<plugin-name>")
        return 0
    
    # Check if input is provided
    if not args.input:
        parser.print_help()
        return 0
    
    # Initialize converter
    converter = MakeContextSimple()
    
    # Load custom styles if provided
    styles = None
    if args.styles:
        styles_path = Path(args.styles)
        if not styles_path.exists():
            print(colorize(f"Error: Styles file not found: {args.styles}", Colors.RED), file=sys.stderr)
            return 1
        styles = styles_path.read_text(encoding="utf-8")
    
    # Collect all files
    files = collect_files(args.input, args.recursive, args.extension)
    
    if not files:
        print(colorize("No files found to convert.", Colors.YELLOW), file=sys.stderr)
        return 1
    
    # Info mode
    if args.info:
        if len(files) == 1:
            return show_info(converter, str(files[0]), args.verbose)
        else:
            print(colorize("Error: --info can only be used with a single file", Colors.RED), file=sys.stderr)
            return 1
    
    # Single file mode
    if len(files) == 1:
        output_path = get_output_path(files[0], args.output, args.llm) if args.output else None
        return convert_single(
            converter,
            str(files[0]),
            output_path,
            args.llm,
            styles,
            args.no_metadata,
            args.verbose,
            args.quiet,
        )
    
    # Batch mode
    if not args.output:
        print(colorize("Error: -o/--output required for batch conversion", Colors.RED), file=sys.stderr)
        return 1
    
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Determine base directory for structure preservation
    base_dir = None
    if args.recursive and args.input:
        for input_str in args.input:
            path = Path(input_str)
            if path.is_dir():
                base_dir = path
                break
    
    success_count = 0
    fail_count = 0
    
    for i, file_path in enumerate(files, 1):
        if not args.quiet:
            print(f"[{i}/{len(files)}] Converting {file_path.name}...", end=" ", flush=True)
        
        output_path = get_output_path(
            file_path, str(output_dir), args.llm,
            preserve_structure=args.recursive,
            base_dir=base_dir,
        )
        
        # Skip if exists and not overwriting
        if output_path.exists() and not args.overwrite:
            if not args.quiet:
                print(colorize("skipped (exists)", Colors.YELLOW))
            continue
        
        result = convert_single(
            converter,
            str(file_path),
            output_path,
            args.llm,
            styles,
            args.no_metadata,
            args.verbose,
            quiet=True,  # Quiet for batch
        )
        
        if result == 0:
            success_count += 1
            if not args.quiet:
                print(colorize("done", Colors.GREEN))
        else:
            fail_count += 1
            if not args.quiet:
                print(colorize("failed", Colors.RED))
    
    # Summary
    if not args.quiet:
        print(colorize("\n" + "=" * 50, Colors.BLUE))
        print(f"Converted: {colorize(str(success_count), Colors.GREEN)}")
        if fail_count > 0:
            print(f"Failed:    {colorize(str(fail_count), Colors.RED)}")
        print(f"Total:     {len(files)}")
    
    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
