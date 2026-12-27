"""
Markdown Data Dictionary Generator

Generates comprehensive markdown documentation for LinkML schemas,
including class diagrams, ERD diagrams, and detailed documentation
for all schema elements.
"""

import base64
import hashlib
import json
import logging
import os
import re
import urllib.request
import zlib
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.dom import minidom

import click
import pydantic
import yaml

from linkml._version import __version__
from linkml.generators.erdiagramgen import ERDiagramGenerator
from linkml.utils.generator import Generator, shared_arguments
from linkml.utils.typereferences import References
from linkml_runtime import SchemaView
from linkml_runtime.linkml_model.meta import (
    ClassDefinition,
    ClassDefinitionName,
    Element,
    EnumDefinition,
    SlotDefinition,
    SubsetDefinition,
    TypeDefinition,
)
from linkml_runtime.utils.formatutils import be, camelcase
from linkml_runtime.utils.yamlutils import extended_str

logger = logging.getLogger(__name__)

# Legend rows: cardinality, Mermaid marker at the range end, meaning, slot, shape in words.
# The markers are the ones that ERDiagramGenerator writes. A markdown cell shows * as emphasis, so the
# cardinality text escapes it.
_ERD_LEGEND_ROWS = [
    ("1..1", "||", "Exactly one", "Required", "two bars"),
    ("0..1", "|o", "Zero or one", "Optional", "circle and bar"),
    ("1..\\*", "}|", "One or more", "Required, multivalued", "crow's foot and bar"),
    ("0..\\*", "}o", "Zero or more", "Optional, multivalued", "crow's foot and circle"),
]
_CLASS_LEGEND_SOURCE = """classDiagram
    direction LR
    Parent <|-- Child : is_a
    Child ..> Mixin : mixin
"""


class MarkdownTable:
    """Simple markdown table generator."""

    def __init__(self, data: list[dict[str, str]]):
        self.data = data

    def get_markdown(self) -> str:
        """Generate markdown table from data"""
        if not self.data:
            return ""

        # Get column headers from first row
        headers = list(self.data[0].keys())

        # Build header row
        header_row = "| " + " | ".join(headers) + " |"

        # Build separator row
        separator_row = "|" + "|".join([" --- " for _ in headers]) + "|"

        # Build data rows
        rows = []
        for row_data in self.data:
            cells = []
            for header in headers:
                cell_value = str(row_data.get(header, ""))
                # Clean up cell content - remove newlines and excessive whitespace
                cell_value = " ".join(cell_value.split())
                # Escape pipe characters in cell content
                cell_value = cell_value.replace("|", "\\|")
                cells.append(cell_value)
            rows.append("| " + " | ".join(cells) + " |")

        # Combine all parts
        table_parts = [header_row, separator_row] + rows
        return "\n".join(table_parts)


def _sanitize_class_name_for_mermaid(name: str) -> str:
    """Sanitize class name for mermaid diagram compatibility"""
    # Replace spaces and special characters with underscores
    # Mermaid doesn't like spaces in class names
    return re.sub(r"[^a-zA-Z0-9_]", "_", name)


class SvgCache:
    """Cache for SVG diagrams using git-like 2-level directory hierarchy."""

    def __init__(self, cache_dir: str | None = None):
        self.cache_dir = cache_dir

    def get_cache_path(self, content_hash: str) -> tuple[str, str] | None:
        """Get cache file path for content hash using git-like 2-level hierarchy."""
        if not self.cache_dir:
            return None

        # Use .kroki-cache subdirectory within cache_dir
        cache_base = Path(self.cache_dir) / ".kroki-cache"

        # Git-like structure: first 2 chars / next 2 chars / rest.svg
        # Example: ab2345acdef -> ab/23/45acdef.svg
        if len(content_hash) < 4:
            # Fallback for short hashes
            level1 = content_hash
            level2 = "00"
            rest = content_hash
        else:
            level1 = content_hash[:2]
            level2 = content_hash[2:4]
            rest = content_hash[4:]

        cache_path = cache_base / level1 / level2 / f"{rest}.svg"

        # Return absolute cache path and path relative to cache_dir for reading
        relative_to_cache = f".kroki-cache/{level1}/{level2}/{rest}.svg"
        return (str(cache_path), relative_to_cache)

    def get(self, diagram_source: str) -> str | None:
        """Return cached SVG content if found, None otherwise."""
        content_hash = hashlib.sha256(diagram_source.encode("utf-8")).hexdigest()

        cache_info = self.get_cache_path(content_hash)
        if not cache_info:
            return None

        cache_file, _ = cache_info
        cache_path = Path(cache_file)

        if cache_path.exists():
            logging.debug(f"Cache hit for diagram (hash: {content_hash[:12]}...)")
            try:
                with open(cache_path, encoding="utf-8") as f:
                    return f.read()
            except Exception as e:
                logging.warning(f"Failed to read cached SVG: {e}")
                return None

        return None

    def save(self, diagram_source: str, svg_content: str) -> None:
        """Save generated SVG to cache."""
        content_hash = hashlib.sha256(diagram_source.encode("utf-8")).hexdigest()

        cache_info = self.get_cache_path(content_hash)
        if not cache_info:
            return

        cache_file, _ = cache_info
        cache_path = Path(cache_file)

        # Create parent directories
        cache_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(cache_path, "w", encoding="utf-8") as f:
                f.write(svg_content)
            logging.debug(f"Cached SVG for diagram (hash: {content_hash[:12]}...)")
        except Exception as e:
            logging.warning(f"Failed to cache SVG: {e}")


class DiagramRenderer:
    """Renders diagrams via Kroki server with caching and SVG post-processing."""

    def __init__(
        self,
        kroki_server: str | None = None,
        diagram_dir: str | None = None,
        pretty_format: bool = False,
        theme_vars: dict[str, str] | None = None,
        dark_theme_vars: dict[str, str] | None = None,
    ):
        self.kroki_server = kroki_server
        self.diagram_dir = diagram_dir
        self.pretty_format = pretty_format
        self.theme_vars = theme_vars
        self.dark_theme_vars = dark_theme_vars
        self._diagram_counter = 0

    def format_svg(self, svg_content: str) -> str:
        """Pretty-format SVG content with proper indentation.

        The content of ``<foreignObject>`` elements is HTML whose whitespace can matter
        (Mermaid sets ``white-space: break-spaces`` on wrapped labels), so it is written unchanged.
        """
        try:
            dom = minidom.parseString(svg_content)

            # Swap each foreignObject's children for a placeholder, so toprettyxml cannot indent them.
            verbatim: dict[str, str] = {}
            for i, foreign_object in enumerate(dom.getElementsByTagName("foreignObject")):
                token = f"@@FOREIGN_OBJECT_{i}@@"
                verbatim[token] = "".join(child.toxml() for child in foreign_object.childNodes)
                while foreign_object.firstChild:
                    foreign_object.removeChild(foreign_object.firstChild)
                foreign_object.appendChild(dom.createTextNode(token))

            pretty_xml = dom.toprettyxml(indent="  ", encoding=None)

            # Remove the XML declaration line if present
            lines = pretty_xml.split("\n")
            if lines and lines[0].startswith("<?xml"):
                lines = lines[1:]

            # Remove extra blank lines that minidom sometimes adds
            cleaned_lines = []
            prev_blank = False
            for line in lines:
                is_blank = not line.strip()
                if is_blank and prev_blank:
                    continue
                cleaned_lines.append(line)
                prev_blank = is_blank

            formatted = "\n".join(cleaned_lines).strip() + "\n"
            for token, content in verbatim.items():
                formatted = formatted.replace(token, content)
            return formatted

        except Exception as e:
            logging.debug(f"Failed to pretty-format SVG: {e}")
            return svg_content

    def render(self, diagram_source: str, diagram_type: str = "mermaid", diagram_name: str | None = None) -> str:
        """Render a diagram, with a second file for a dark colour scheme when dark theme variables are set.

        The two image references end in ``#only-light`` and ``#only-dark``, which Material for MkDocs
        shows in the matching scheme. An inline diagram (no server or no directory) is rendered once.
        """
        light = self._render_one(diagram_source, diagram_type, diagram_name, self.theme_vars)
        if not (self.dark_theme_vars and light.startswith("![")):
            return light
        if not diagram_name:
            diagram_name = Path(light[light.rindex("(") + 1 : -1]).stem
        dark = self._render_one(diagram_source, diagram_type, f"{diagram_name}_dark", self.dark_theme_vars)
        if not dark.startswith("!["):
            return light
        return f"{light[:-1]}#only-light){dark[:-1]}#only-dark)"

    def _render_one(
        self, diagram_source: str, diagram_type: str, diagram_name: str | None, theme_vars: dict[str, str] | None
    ) -> str:
        """Render diagram via Kroki server with caching, or return mermaid code block if no server."""
        clean_source = diagram_source.strip()
        if clean_source.startswith(f"```{diagram_type}"):
            lines = clean_source.split("\n")
            clean_source = "\n".join(lines[1:-1]) if len(lines) > 2 else clean_source

        if theme_vars:
            init_directive = json.dumps({"theme": "base", "themeVariables": theme_vars})
            clean_source = f"%%{{init: {init_directive}}}%%\n{clean_source}"

        if not self.kroki_server:
            return f"```{diagram_type}\n{clean_source}\n```"

        try:
            svg_content = None
            cache = SvgCache(self.diagram_dir)

            cached_svg = cache.get(clean_source)
            if cached_svg:
                svg_content = cached_svg
            else:
                logging.debug(f"Cache miss for diagram '{diagram_name or 'unnamed'}', fetching from Kroki")
                source_size_kb = len(clean_source.encode("utf-8")) / 1024

                if source_size_kb > 1.0:
                    logging.debug(f"Diagram '{diagram_name or 'unnamed'}' is {source_size_kb:.1f}KB, using POST")
                    kroki_url = f"{self.kroki_server.rstrip('/')}/{diagram_type}/svg"
                    req = urllib.request.Request(
                        kroki_url,
                        data=clean_source.encode("utf-8"),
                        headers={"Content-Type": "text/plain; charset=utf-8"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=60) as response:
                        svg_content = response.read().decode("utf-8")
                else:
                    compressed = zlib.compress(clean_source.encode("utf-8"), level=9)
                    encoded = base64.urlsafe_b64encode(compressed).decode("utf-8")
                    kroki_url = f"{self.kroki_server.rstrip('/')}/{diagram_type}/svg/{encoded}"
                    req = urllib.request.Request(kroki_url, method="GET")
                    with urllib.request.urlopen(req, timeout=30) as response:
                        svg_content = response.read().decode("utf-8")

                if svg_content:
                    cache.save(clean_source, svg_content)

            if svg_content is None:
                raise Exception("Failed to get SVG content from Kroki")

            if self.pretty_format:
                svg_content = self.format_svg(svg_content)

            if self.diagram_dir:
                diagram_path = Path(self.diagram_dir)
                diagram_path.mkdir(parents=True, exist_ok=True)

                if diagram_name:
                    filename = f"{diagram_name}.svg"
                else:
                    self._diagram_counter += 1
                    filename = f"diagram_{self._diagram_counter}.svg"

                svg_file = diagram_path / filename
                with open(svg_file, "w", encoding="utf-8") as f:
                    f.write(svg_content)

                relative_dir = Path(self.diagram_dir).name
                relative_path = f"{relative_dir}/{filename}"
                return f"![{diagram_name or 'Diagram'}]({relative_path})"
            else:
                return svg_content

        except Exception as e:
            diagram_desc = f"'{diagram_name}'" if diagram_name else "unnamed diagram"
            logging.warning(f"Failed to render {diagram_desc} with Kroki: {e}")
            return f"```{diagram_type}\n{clean_source}\n```"


class ClassRelationship(pydantic.BaseModel):
    base: str
    derived: str
    relationship_type: str = "inheritance"  # "inheritance" or "mixin"

    def __str__(self) -> str:
        safe_base = _sanitize_class_name_for_mermaid(self.base)
        safe_derived = _sanitize_class_name_for_mermaid(self.derived)
        if self.relationship_type == "mixin":
            return f"{safe_base} ..> {safe_derived}"  # ClassA ..> MixinB (ClassA uses MixinB)
        else:
            return f"{safe_base} <|-- {safe_derived}"  # inheritance

    def __hash__(self) -> int:
        return hash((self.base, self.derived, self.relationship_type))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ClassRelationship):
            return NotImplemented
        return (self.base, self.derived, self.relationship_type) == (other.base, other.derived, other.relationship_type)


# Mermaid style of the class that a per-class diagram is about.
_FOCUS_STYLE = "fill:#fde68a,stroke:#b45309,stroke-width:3px"

_URI_ATTRIBUTES = ("class_uri", "slot_uri", "enum_uri")
_MAPPING_KINDS = (
    ("mappings", "Mappings"),
    ("exact_mappings", "Exact mappings"),
    ("close_mappings", "Close mappings"),
    ("broad_mappings", "Broad mappings"),
    ("narrow_mappings", "Narrow mappings"),
    ("related_mappings", "Related mappings"),
)


class ClassDiagram(pydantic.BaseModel):
    relationships: set[ClassRelationship] = set({})
    # The class to highlight, when the diagram belongs to one class section.
    focus: str | None = None
    # The Mermaid style applied to the focused class.
    focus_style: str = _FOCUS_STYLE

    def add_relationship(self, base: str, derived: str, relationship_type: str = "inheritance") -> None:
        self.relationships |= {ClassRelationship(base=base, derived=derived, relationship_type=relationship_type)}

    def __str__(self) -> str:
        # Sort relationships for deterministic output
        sorted_rels = sorted(self.relationships, key=lambda r: (r.relationship_type, r.base, r.derived))
        rels = "\n".join([str(r) for r in sorted_rels])
        highlight = f"style {_sanitize_class_name_for_mermaid(self.focus)} {self.focus_style}\n" if self.focus else ""
        return f"classDiagram\n{rels}\n{highlight}"


@dataclass
class MarkdownDataDictGen(Generator):
    """
    Generates single page data dictionary for a LinkML schema

    All schema elements (class, slot, type, enum) are placed into a single document, with a ERD diagram at the top

    The markdown is suitable to create discussion documents used while developing a new data model
    """

    # ClassVars
    generatorname = os.path.basename(__file__)
    generatorversion = "0.0.1"
    directory_output = True
    valid_formats = ["md"]
    visit_all_class_slots = False
    uses_schemaloader = True

    # ObjectVars
    anchor_style: str = "mkdocs"
    output: str | None = None
    image_directory: str | None = None
    classes: set[ClassDefinitionName] = None
    image_dir: bool = False
    index_file: str = "index.md"
    noimages: bool = False
    noyuml: bool = False
    no_types_dir: bool = False
    warn_on_exist: bool = False
    gen_classes: set[ClassDefinitionName] | None = None
    gen_classes_neighborhood: References | None = None
    separate_erd_components: bool = True
    omit_standalone_classes: bool = False
    debug: bool = False
    kroki_server: str | None = None
    diagram_dir: str | None = None
    pretty_format_svg: bool = False
    erd_legend: bool = False
    erd_exclude_slots: tuple[str, ...] = ()
    uris: bool = False
    diagram_theme_vars: str | dict[str, str] | None = None
    diagram_dark_theme_vars: str | dict[str, str] | None = None
    diagram_focus_style: str = _FOCUS_STYLE
    group_by_source: bool = False
    erd_per_section: bool = False
    source_order: str | tuple[str, ...] | None = None
    _source_headings: dict[str, str] | None = None
    _section_names: dict[str, str] | None = None
    _diagram_counter: int = 0

    schema_classes = set[ClassDefinition]

    def visit_schema(
        self,
        output: str | None = None,
        classes: set[ClassDefinitionName] | None = None,
        image_dir: bool = False,
        index_file: str = "index.md",
        noimages: bool = False,
        **_,
    ) -> str:
        """Generate markdown documentation for the entire schema."""
        self._initialize_generation(output, classes)

        items = []
        items.extend(self._generate_header())
        items.extend(self._generate_diagrams())
        if self.group_by_source:
            items.extend(self._generate_source_sections())
            items.extend(self._generate_slot_sections())
        else:
            items.extend(self._generate_class_sections())
            items.extend(self._generate_slot_sections())
            items.extend(self._generate_enum_sections())

        # Filter out None items and join
        items = [item for item in items if item is not None]
        output = "\n".join(items) + "\n"
        return pad_heading(output)

    def _initialize_generation(self, output: str, classes: set[ClassDefinitionName]) -> None:
        """Initialize generation parameters and validate inputs."""
        self.gen_classes = classes if classes else []
        for cls in self.gen_classes:
            if cls not in self.schema.classes:
                raise ValueError(f"Unknown class name: {cls}")

        if self.gen_classes:
            self.gen_classes_neighborhood = self.neighborhood(list(self.gen_classes))

        self.output = output
        self.schema_class_names = {c.name for c in self.schema.classes.values()}
        theme_vars = self.diagram_theme_vars
        if isinstance(theme_vars, str):
            with open(theme_vars) as theme_vars_file:
                theme_vars = yaml.safe_load(theme_vars_file)
        dark_theme_vars = self.diagram_dark_theme_vars
        if isinstance(dark_theme_vars, str):
            with open(dark_theme_vars) as dark_theme_vars_file:
                dark_theme_vars = yaml.safe_load(dark_theme_vars_file)
        self._diagram_renderer = DiagramRenderer(
            kroki_server=self.kroki_server,
            diagram_dir=self.diagram_dir,
            pretty_format=self.pretty_format_svg,
            theme_vars=theme_vars,
            dark_theme_vars=dark_theme_vars,
        )

    def _generate_header(self) -> list[str]:
        """Generate the document header with metadata."""
        return [
            self.frontmatter(f"{self.schema.name.upper()}"),
            self.para(f"**metamodel version:** {self.schema.metamodel_version}\n\n**version:** {self.schema.version}"),
            self.para(be(self.schema.description)),
        ]

    def _generate_diagrams(self) -> list[str | None]:
        """Generate class and ERD diagrams."""
        items: list[str | None] = []

        if self.erd_legend:
            items.extend(self._generate_diagram_legend())

        # Class Diagram
        items.append(self.header(2, "Class Diagram"))
        items.append(self._diagram_renderer.render(str(self.full_class_diagram()), diagram_name="class_diagram"))

        # ERD Diagram(s)
        if self.separate_erd_components:
            items.extend(self._generate_component_erd_diagrams())
        else:
            # Original single ERD diagram
            erd_gen = self._get_full_erd_generator()
            items.append(self.header(2, "ERD Diagram"))
            items.append(self._diagram_renderer.render(erd_gen.serialize(), diagram_name="erd_diagram"))

        return items

    def _generate_diagram_legend(self) -> list[str | None]:
        """Explain the connector shapes of the ERD and the class diagram."""
        items: list[str | None] = [self.header(2, "Diagram Legend")]
        items.append(
            self.para(
                "An ERD line runs from the class that owns a slot to the class that is the range of the slot. "
                "The label is the slot name. The owner end is always exactly one. "
                "The shape at the range end shows the cardinality of the slot."
            )
        )
        rows = []
        for cardinality, marker, meaning, slot, shape_words in _ERD_LEGEND_ROWS:
            source = f'erDiagram\n    direction LR\n    Owner ||--{marker} Range : "slot"\n'
            name = "erd_legend_" + meaning.lower().replace(" ", "_")
            picture = self._diagram_renderer.render(source, diagram_name=name)
            # A table cell holds an image reference. Without one, the cell describes the shape in words.
            shape = re.sub(r"!\[[^\]]*\]", f"![{shape_words}]", picture) if picture.startswith("![") else shape_words
            rows.append({"Cardinality": cardinality, "Shape at the range end": shape, "Meaning": meaning, "Slot": slot})
        # The blank line keeps the diagram that follows out of the table.
        items.append(MarkdownTable(rows).get_markdown() + "\n")
        items.append(
            self.para(
                "A many-to-many link appears as two one-to-many lines that meet at an association class. "
                "In the class diagram, a solid line with a hollow triangle joins a parent class to a class "
                "that inherits from it (`is_a`). A dashed arrow joins a class to a mixin that it uses. "
                "In the diagram of a class section, the class itself has a yellow fill."
            )
        )
        items.append(self._diagram_renderer.render(_CLASS_LEGEND_SOURCE, diagram_name="class_diagram_legend"))
        return items

    def _generate_component_erd_diagrams(self) -> list[str | None]:
        """Generate separate ERD diagrams for each connected component."""
        items: list[str | None] = []

        connected_components, base_classes, truly_standalone_classes = self._detect_erd_connected_components()

        # Generate diagrams for connected components
        if connected_components:
            if len(connected_components) == 1:
                items.append(self.header(2, "ERD Diagram"))
            else:
                items.append(self.header(2, "ERD Diagrams"))

            for i, component in enumerate(connected_components, 1):
                # Sort component classes for consistent output
                sorted_classes = sorted(component)
                if len(connected_components) > 1:
                    component_name = (
                        f"Component {i} ({', '.join(sorted_classes[:3])}{'...' if len(sorted_classes) > 3 else ''})"
                    )
                    items.append(self.header(3, component_name))

                erd_gen = self._get_full_erd_generator()
                component_diagram = erd_gen.serialize_classes(list(component), follow_references=False, max_hops=0)

                # Use "erd_diagram" for single component (main ERD), otherwise use component-specific names
                if len(connected_components) == 1:
                    diagram_name = "erd_diagram"
                else:
                    diagram_name = f"erd_{sorted_classes[0].lower()}" if sorted_classes else f"erd_component_{i}"

                items.append(self._diagram_renderer.render(component_diagram, diagram_name=diagram_name))

        # Generate section for base classes (classes used as parents but have no direct relationships)
        if base_classes and not self.omit_standalone_classes:
            items.append(self.header(2, "Base Classes"))
            items.append(
                self.para("Foundational classes in the hierarchy (root classes and direct children of Thing):")
            )
            items.append(self._generate_classes_table(base_classes))

        # Generate section for truly standalone classes
        if truly_standalone_classes and not self.omit_standalone_classes:
            items.append(self.header(2, "Standalone Classes"))
            items.append(
                self.para(
                    "These classes are completely isolated with no relationships and are not used as base classes:"
                )
            )
            items.append(self._generate_classes_table(truly_standalone_classes))

        return items

    def _generate_class_sections(self) -> list[str]:
        """Generate documentation for all class types."""
        items = []
        abstract_classes, concrete_classes, mixins = self._categorize_classes()

        # Abstract Classes
        if abstract_classes:
            items.append(self.header(2, "Abstract Classes"))
            for cls in abstract_classes:
                logger.info(f"Processing abstract class {cls.name}")
                items.extend(self.describe_class(cls))
                items.append("\n\n")

        # Concrete Classes
        if concrete_classes:
            items.append(self.header(2, "Classes"))
            for cls in concrete_classes:
                logger.info(f"Processing class {cls.name}")
                items.extend(self.describe_class(cls))
                items.append("\n\n")

        # Mixins
        if mixins:
            items.append(self.header(2, "Mixins"))
            for cls in mixins:
                items.extend(self.describe_class(cls))

        return items

    def _source_schemas(self) -> list[tuple[str, str, str | None, str]]:
        """Return (id, heading, description, name) of every schema in the import closure, in import order.

        The heading is the schema title, or its name when it has none, without the leading words
        it shares with the title of the importing schema ("Task Model base" under "Task Model" reads "Base").
        """
        view = SchemaView(self.schema_location)
        closure = view.imports_closure(imports=True)
        root = view.schema
        root_title = str(root.title or root.name)
        found = []
        for name in closure:
            sch = view.schema_map[name]
            heading = str(sch.title) if sch.title else str(sch.name).capitalize()
            if heading != root_title and heading.startswith(root_title + " "):
                # the rest starts a heading, so it gets a capital; a title without the prefix stays as written
                heading = heading[len(root_title) + 1 :]
                heading = heading[:1].upper() + heading[1:]
            found.append((str(sch.id), heading, sch.description, str(sch.name)))
        order = self.source_order
        if isinstance(order, str):
            order = [n.strip() for n in order.split(",") if n.strip()]
        if order:
            names = [entry[3] for entry in found]
            unknown = [n for n in order if n not in names]
            if unknown:
                raise ValueError(f"Unknown schema name in source order: {', '.join(unknown)}")
            rank = {n: i for i, n in enumerate(order)}
            # sorted is stable: unlisted schemas keep import order and follow the listed ones
            found.sort(key=lambda entry: rank.get(entry[3], len(rank)))
        return found

    def _generate_source_sections(self) -> list[str]:
        """Generate classes and enums under one section for each schema that defines them."""
        items = []
        by_source_classes: dict[str, list[ClassDefinition]] = {}
        by_source_enums: dict[str, list[EnumDefinition]] = {}

        def rank_key(elem):
            rank = getattr(elem, "rank", None)
            return (rank if rank is not None else float("inf"), elem.name)

        sources = self._source_schemas()
        self._section_names = {sid: name for sid, _, _, name in sources}
        self._source_headings = {name: heading for _, heading, _, name in sources}
        for cls in sorted(self.schema.classes.values(), key=rank_key):
            by_source_classes.setdefault(self._section_of(cls), []).append(cls)
        for enu in sorted(self.schema.enums.values(), key=rank_key):
            by_source_enums.setdefault(self._section_of(enu), []).append(enu)

        def kind_order(cls: ClassDefinition) -> int:
            return 2 if cls.mixin else 1 if not cls.abstract else 0

        shown = [
            (key, heading, description, sid)
            for sid, heading, description, key in sources
            if by_source_classes.get(key) or by_source_enums.get(key)
        ]
        index_rows = [
            {
                "Section": f"[{name}](#{self._heading_slug(name)})",
                "Schema": f"`{sid}`",
                "Classes": str(len(by_source_classes.get(key, []))),
                "Enums": str(len(by_source_enums.get(key, []))),
            }
            for key, name, _, sid in shown
        ]
        if index_rows:
            items.append(self.header(2, "Sources"))
            items.append(MarkdownTable(index_rows).get_markdown())
        for key, name, description, sid in shown:
            classes = sorted(by_source_classes.get(key, []), key=kind_order)
            enums = by_source_enums.get(key, [])
            items.append(self.header(2, name))
            items.append(f"Schema `{sid}`\n")
            if description:
                items.append(f"{description.strip()}\n")
            items.append(self._source_index_table(classes, enums))
            if self.erd_per_section and classes:
                items.append(self._section_erd(name, classes))
            for cls in classes:
                logger.info(f"Processing class {cls.name} from {name}")
                items.extend(self.describe_class(cls))
                items.append("\n\n")
            for enu in enums:
                items.extend(self.describe_enum(enu))
        return items

    def _section_of(self, element: Element) -> str:
        """Name of the section of an element: its `section` annotation, else the schema that defines it."""
        # A slot that `slot_usage` narrows carries its annotations as a JsonObj, which has no `get`.
        annotations = element.annotations
        tag = annotations["section"] if annotations and "section" in annotations else None
        if tag is not None:
            name = str(getattr(tag, "value", tag))
            if name not in self._section_names.values():
                raise ValueError(f"Unknown section {name!r} on {element.name}")
            return name
        return self._section_names.get(str(element.from_schema), "")

    def _section_erd(self, heading: str, classes: list[ClassDefinition]) -> str | None:
        """ERD of the classes of one section and the classes their slots point at; None without a link."""
        if not hasattr(self, "_section_erd_generator"):
            self._section_erd_generator = ERDiagramGenerator(
                self.schema_location,
                exclude_attributes=True,
                structural=False,
                exclude_slots=self.erd_exclude_slots,
            )
        names = [cls.name for cls in classes]
        diagram = self._section_erd_generator.serialize_classes(names, follow_references=False, max_hops=0)
        if "--" not in diagram:
            return None
        slug = self._heading_slug(heading).replace("-", "_")
        return self._diagram_renderer.render(diagram, diagram_name=f"section_{slug}_erd")

    @staticmethod
    def _heading_slug(heading: str) -> str:
        """Anchor that mkdocs gives a heading: lower case, punctuation dropped, spaces to hyphens."""
        return re.sub(r"\s+", "-", re.sub(r"[^\w\s-]", "", heading.lower()).strip())

    def _source_index_table(self, classes: list[ClassDefinition], enums: list[EnumDefinition]) -> str:
        """Table of the classes and enums of one source section, each linked to its entry."""
        rows = []
        for cls in classes:
            kind = "Mixin" if cls.mixin else "Abstract class" if cls.abstract else "Class"
            rows.append(
                {"Name": self.class_link(cls, use_desc=False), "Kind": kind, "Description": self._one_line(cls)}
            )
        for enu in enums:
            rows.append(
                {"Name": self.enum_link(enu, use_desc=False), "Kind": "Enum", "Description": self._one_line(enu)}
            )
        return MarkdownTable(rows).get_markdown() if rows else ""

    @staticmethod
    def _one_line(element: Element) -> str:
        return " ".join(element.description.split()) if element.description else ""

    def _categorize_classes(self) -> tuple[list[ClassDefinition], list[ClassDefinition], list[ClassDefinition]]:
        """Categorize classes into abstract, concrete, and mixins with rank-based sorting."""
        abstract_classes = []
        concrete_classes = []
        mixins = []

        # Sort classes by rank (if exists) then alphabetically
        def class_sort_key(cls):
            rank = getattr(cls, "rank", None)
            rank_value = rank if rank is not None else float("inf")
            return (rank_value, cls.name)

        for cls in sorted(self.schema.classes.values(), key=class_sort_key):
            if cls.mixin:
                mixins.append(cls)
            elif cls.abstract:
                abstract_classes.append(cls)
            else:
                concrete_classes.append(cls)

        return abstract_classes, concrete_classes, mixins

    def _generate_enum_sections(self) -> list[str]:
        """Generate documentation for enums with rank-based sorting."""
        items = []

        # Sort enums by rank (if exists) then alphabetically
        def enum_sort_key(enum):
            rank = getattr(enum, "rank", None)
            rank_value = rank if rank is not None else float("inf")
            return (rank_value, enum.name)

        enums = sorted(self.schema.enums.values(), key=enum_sort_key)

        if enums:
            items.append(self.header(2, "Enums"))
            for enum in enums:
                items.extend(self.describe_enum(enum))

        return items

    def _generate_slot_sections(self) -> list[str]:
        """Generate documentation for all slots as a comprehensive table."""
        items = []

        # Attribute slots show their alias (the attribute name) instead of the <class>__<attribute> name
        def display_name(slot):
            return slot.alias or slot.name

        # Sort slots with priority slots (id, name, description) first, then by rank, then alphabetically
        def slot_sort_key(slot):
            priority_slots = ["id", "name", "description"]

            # Primary sort by priority slots
            if display_name(slot) in priority_slots:
                primary_sort = priority_slots.index(display_name(slot))
            else:
                primary_sort = len(priority_slots)

            # Secondary sort by rank (if exists)
            rank = getattr(slot, "rank", None)
            rank_value = rank if rank is not None else float("inf")

            # Tertiary sort alphabetically, with the full name keeping same-named attributes apart
            return (primary_sort, rank_value, display_name(slot), slot.name)

        slots = sorted(self.schema.slots.values(), key=slot_sort_key)

        if slots:
            items.append(self.header(2, "Slots"))

            # Classes using each slot, keyed by the slot's name in self.schema
            classes_using: dict[str, set[str]] = {}
            # The induced slot of one user, which carries the cardinality that the class tables show.
            induced_by_name: dict[str, SlotDefinition] = {}
            for cls in self.schema.classes.values():
                for induced in self._collect_all_class_slots(cls):
                    schema_name = self._schema_slot_name(induced, cls)
                    classes_using.setdefault(schema_name, set()).add(cls.name)
                    induced_by_name.setdefault(schema_name, induced)

            # Slots that agree on name, range and cardinality share one row. They can differ in
            # wording only. A class narrows a slot with slot_usage, which adds a slot per class. The
            # merged row keeps one anchor for each merged slot, so links from the class tables still
            # resolve. The row shows the description of the base slot; the class tables show the rest.
            # A base slot that every class narrows has no users. Its row adds nothing, so skip it.
            names_with_users = {display_name(s) for s in slots if classes_using.get(s.name)}
            rows: dict[tuple, dict] = {}
            for slot in slots:
                slot_name = display_name(slot)
                if not classes_using.get(slot.name) and slot_name in names_with_users:
                    continue
                # The induced slot has the cardinality of the class tables. The schema slot can lose a
                # slot_usage that relaxes a required slot.
                shown = induced_by_name.get(slot.name, slot)
                range_display = self.class_type_link(shown.range) if shown.range else ""
                cardinality = self.predicate_cardinality(shown)
                group = self._section_of(slot) if self.group_by_source else ""
                key = (group, slot_name, range_display, cardinality)
                row = rows.setdefault(key, {"anchors": [], "classes": set(), "desc": "", "group": group})
                row["anchors"].append(self._slot_anchor(slot.name))
                row["classes"] |= classes_using.get(slot.name, set())
                if not row["desc"]:
                    base = self.schema.slots.get(slot_name)
                    source = base if base is not None else slot
                    row["desc"] = source.description.strip() if source.description else ""
                    row["uris"] = self._uri_lines(source) if self.uris else []

            # Build table data
            table_data = []
            for (_, slot_name, range_display, cardinality), row in rows.items():
                desc = row["desc"]
                used_by_links = ", ".join(self.class_link(cls_name) for cls_name in sorted(row["classes"]))
                # Add HTML anchor tags before the slot name, with description underneath (not bold)
                name_with_anchor = "".join(f'<a id="{anchor}"></a>' for anchor in row["anchors"]) + f"**{slot_name}**"
                if desc:
                    # Add description on new line without bold
                    name_with_anchor += f"<br/>{desc}"
                for line in row.get("uris", []):
                    name_with_anchor += f"<br/>{line}"
                # Combine cardinality and range on separate lines
                type_info = f"{cardinality}<br/>{range_display}" if range_display else cardinality
                table_data.append(
                    {
                        "Name": name_with_anchor,
                        "Cardinality/Range": type_info,
                        "Used By": used_by_links,
                        "_group": row["group"],
                    }
                )

            if self.group_by_source:
                # One table for each source section, in the order of the sections; a slot whose
                # schema is not a section of its own goes last
                headings = self._source_headings or {}
                for sid in [*headings, None]:
                    part = [
                        {k: v for k, v in r.items() if k != "_group"}
                        for r in table_data
                        if (r["_group"] == sid if sid is not None else r["_group"] not in headings)
                    ]
                    if part:
                        items.append(self.header(3, headings[sid] if sid is not None else "Other"))
                        items.append(MarkdownTable(part).get_markdown())
            elif table_data:
                plain = [{k: v for k, v in r.items() if k != "_group"} for r in table_data]
                items.append(MarkdownTable(plain).get_markdown())

        return items

    def _generate_classes_table(self, class_names: set[str]) -> str:
        """Generate a markdown table of classes with their descriptions and links."""
        table_data = []

        # Sort class names alphabetically for consistent output
        for class_name in sorted(class_names):
            cls = self.schema.classes.get(class_name)
            if cls:
                # Create link to the class anchor
                class_link = self.class_link(cls, use_desc=False)
                description = cls.description if cls.description else ""
                # Clean up description - remove newlines and excessive whitespace
                description = " ".join(description.split()) if description else ""

                table_data.append({"Class": class_link, "Description": description})

        if table_data:
            table = MarkdownTable(table_data)
            return table.get_markdown()
        else:
            return ""

    def _detect_erd_connected_components(self) -> tuple[list[set[str]], set[str], set[str]]:
        """Detect connected components in ERD graph, returning (components, base_classes, standalone_classes)."""
        # Build adjacency list of class relationships
        adjacency = {}
        all_classes = set()

        # Get all concrete classes (non-abstract, non-mixin)
        for cls in self.schema.classes.values():
            if not cls.abstract and not cls.mixin:
                all_classes.add(cls.name)
                adjacency[cls.name] = set()

        # Add edges based on slot relationships
        for cls in self.schema.classes.values():
            if not cls.abstract and not cls.mixin:
                # Check all slots for this class
                for slot_name in cls.slots:
                    slot = self.schema.slots.get(slot_name)
                    if slot and slot.range in all_classes:
                        # Add bidirectional edge
                        adjacency[cls.name].add(slot.range)
                        adjacency[slot.range].add(cls.name)

                # Also check attributes (inline slots)
                if cls.attributes:
                    for attr_name, attr_def in cls.attributes.items():
                        if attr_def.range in all_classes:
                            adjacency[cls.name].add(attr_def.range)
                            adjacency[attr_def.range].add(cls.name)

        # Find connected components using DFS
        visited = set()
        components = []

        def dfs(node, component):
            if node in visited:
                return
            visited.add(node)
            component.add(node)
            for neighbor in adjacency.get(node, set()):
                dfs(neighbor, component)

        for cls_name in sorted(all_classes):
            if cls_name not in visited:
                component = set()
                dfs(cls_name, component)
                components.append(component)

        # Separate connected components from singleton components
        connected_components = []
        singleton_classes = set()

        for component in components:
            if len(component) == 1:
                singleton_classes.update(component)
            else:
                connected_components.append(component)

        # Sort connected components by their first class name (alphabetically) for deterministic ordering
        connected_components.sort(key=min)

        # Now classify singleton classes into base classes vs truly standalone
        base_classes = set()
        truly_standalone_classes = set()

        # Get all classes that are in connected components (have relationships)
        classes_with_relationships = set()
        for component in connected_components:
            classes_with_relationships.update(component)

        # Helper function to check if a class has children
        def has_children(class_name: str) -> bool:
            for cls in self.schema.classes.values():
                if cls.is_a == class_name:
                    return True
            return False

        # First, add base classes to the set (regardless of relationships):
        # 1. Thing itself
        # 2. Direct children of Thing (is_a == "Thing")
        # 3. Root classes with no parent (no is_a) that have children
        for cls_name, cls_def in self.schema.classes.items():
            if cls_name == "Thing":
                base_classes.add(cls_name)
            elif cls_def and cls_def.is_a == "Thing":
                base_classes.add(cls_name)
            elif cls_def and not cls_def.is_a:
                # Root classes with no parent - only include if they have children
                if has_children(cls_name):
                    base_classes.add(cls_name)

        # Now classify singleton classes
        for singleton_class in singleton_classes:
            # Skip if already in base classes
            if singleton_class in base_classes:
                continue

            # A class with a parent, a mixin or a child belongs to the hierarchy, so it is not isolated
            cls_def = self.schema.classes[singleton_class]
            if cls_def.is_a or cls_def.mixins or has_children(singleton_class):
                continue

            truly_standalone_classes.add(singleton_class)

        return connected_components, base_classes, truly_standalone_classes

    def _class_descendants_have_relationships(self, class_name: str, classes_with_relationships: set[str]) -> bool:
        """Check if any descendants of a class have relationships (recursively)."""
        for cls in self.schema.classes.values():
            if not cls.abstract and not cls.mixin and cls.is_a == class_name:
                if cls.name in classes_with_relationships:
                    return True
                # Recursively check descendants
                if self._class_descendants_have_relationships(cls.name, classes_with_relationships):
                    return True
        return False

    def local_class_diagram(self, cls: ClassDefinition) -> ClassDiagram:
        """Generate a local class diagram showing relationships for a specific class."""
        class_diagram = ClassDiagram(focus=cls.name, focus_style=self.diagram_focus_style)

        # Add inheritance relationships (ancestors)
        self._add_ancestor_relationships(cls, class_diagram)

        # Add mixin relationships
        if cls.mixins:
            for mixin in sorted(cls.mixins):
                class_diagram.add_relationship(base=cls.name, derived=mixin, relationship_type="mixin")

        # Add child relationships
        children = self.get_class_children(cls.name)
        for child in children:
            class_diagram.add_relationship(base=cls.name, derived=child)

        return class_diagram

    def _add_ancestor_relationships(self, cls: ClassDefinition, diagram: ClassDiagram) -> None:
        """Recursively add ancestor relationships to the diagram."""
        if cls.is_a:
            diagram.add_relationship(base=cls.is_a, derived=cls.name)
            parent_cls = self.schema.classes.get(cls.is_a)
            if parent_cls:
                self._add_ancestor_relationships(parent_cls, diagram)

    def full_class_diagram(self) -> ClassDiagram:
        """Generate a diagram showing all inheritance relationships in the schema."""
        class_diagram = ClassDiagram()
        for cls in sorted(self.schema.classes.values(), key=lambda c: c.name):
            if cls.is_a:
                class_diagram.add_relationship(base=cls.is_a, derived=cls.name)
        return class_diagram

    def describe_enum(self, enu: EnumDefinition) -> list[str]:
        """Generate comprehensive documentation for an enum."""
        items = []

        # Basic enum information
        class_curi = self.namespaces.uri_or_curie_for(str(self.namespaces._base), camelcase(enu.name))
        class_uri = self.namespaces.uri_for(class_curi)
        items.append(self.element_header(enu, camelcase(enu.name), class_curi, class_uri))

        # Enum values table
        items.extend(self._generate_enum_values_table(enu))

        # Usage information
        items.extend(self._generate_enum_usage_section(enu))

        return items

    def _generate_enum_values_table(self, enu: EnumDefinition) -> list[str]:
        """Generate table of enum values with rank-based sorting."""
        items = []
        attributes = []

        # Sort enum values by rank (if exists) then by text
        def value_sort_key(value):
            rank = getattr(value, "rank", None)
            rank_value = rank if rank is not None else float("inf")
            return (rank_value, value.text or "")

        for value in sorted(enu.permissible_values.values(), key=value_sort_key):
            attributes.append(
                {
                    "Text": value.text,
                    "Meaning:": value.meaning,
                    "Description": value.description if value.description else "",
                }
            )

        if attributes:
            table = MarkdownTable(attributes)
            items.append(table.get_markdown())

        return items

    def _other_section_note(self, enu: EnumDefinition, class_name: str) -> str:
        """Name the section of a class that sits in a different source section than the enum."""
        if not self._source_headings:
            return ""
        user = self.schema.classes.get(class_name)
        if user is None or self._section_of(user) == self._section_of(enu):
            return ""
        heading = self._source_headings.get(self._section_of(user))
        return f" (also used in {heading})" if heading else ""

    def _generate_enum_usage_section(self, enu: EnumDefinition) -> list[str]:
        """Generate the 'Used by' section for an enum."""
        items = []

        if enu.name in self.synopsis.enumrefs:
            enu_refs = self.synopsis.enumrefs.get(enu.name)
            if enu_refs:
                items.append(self.header(4, "Used by"))
                for slot_name in sorted(enu_refs.slotrefs):
                    slot = self.schema.slots[slot_name]
                    for domain in sorted(slot.domain_of):
                        items.append(
                            self.bullet(
                                f" **{self.class_link(domain)}** "
                                f"*{self.slot_link(slot, add_subset=False)}*{self.predicate_cardinality(slot)}"
                                f"{self._other_section_note(enu, domain)} "
                            )
                        )

        return items

    def describe_class(self, cls: ClassDefinition) -> list[str]:
        """Generate comprehensive documentation for a class."""
        items = []

        # Basic class information
        class_curi = self.namespaces.uri_or_curie_for(str(self.namespaces._base), camelcase(cls.name))
        class_uri = self.namespaces.uri_for(class_curi)
        items.append(self.element_header(cls, camelcase(cls.name), class_curi, class_uri))

        # Add YAML definition if debug mode is enabled
        if self.debug:
            items.extend(self._generate_class_yaml_definition(cls))

        # Gather class relationships
        class_relationships = self._gather_class_relationships(cls)

        # Add class diagram
        items.extend(self._generate_class_diagram(cls, class_relationships))

        # Add identifier prefixes
        if cls.id_prefixes:
            items.append(self.header(3, "Identifier prefixes"))
            for prefix in cls.id_prefixes:
                items.append(self.bullet(f"{prefix}"))

        # Add attributes section
        items.extend(self._generate_attributes_section(cls))

        # Add relationship sections
        items.extend(self._generate_relationship_sections(cls, class_relationships))

        return items

    def _clean_extended_str(self, obj: Any) -> Any:
        """Recursively convert extended_str objects to plain strings."""

        if isinstance(obj, extended_str):
            # Convert extended_str to plain string
            return str(obj)
        elif isinstance(obj, dict):
            # Recursively clean dictionary values
            return {k: self._clean_extended_str(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            # Recursively clean list items
            return [self._clean_extended_str(item) for item in obj]
        else:
            # Return other types as-is
            return obj

    def _generate_class_yaml_definition(self, cls: ClassDefinition) -> list[str]:
        """Generate collapsible YAML definition of the class for debugging."""

        items = []

        # Create a simplified dict representation of the class
        class_dict = {}

        # Add key class properties
        if cls.is_a:
            class_dict["is_a"] = str(cls.is_a)
        if cls.mixins:
            class_dict["mixins"] = [str(m) for m in cls.mixins]
        if cls.abstract:
            class_dict["abstract"] = cls.abstract
        if cls.mixin:
            class_dict["mixin"] = cls.mixin
        if cls.description:
            class_dict["description"] = str(cls.description)
        if cls.slots:
            class_dict["slots"] = [str(s) for s in cls.slots]
        if cls.slot_usage:
            slot_usage_dict = {}
            for k, v in cls.slot_usage.items():
                slot_dict = {}
                if v.range:
                    slot_dict["range"] = str(v.range)
                if v.required is not None:
                    slot_dict["required"] = v.required
                if v.multivalued is not None:
                    slot_dict["multivalued"] = v.multivalued
                if v.description:
                    slot_dict["description"] = str(v.description)
                if slot_dict:
                    slot_usage_dict[str(k)] = slot_dict
            if slot_usage_dict:
                class_dict["slot_usage"] = slot_usage_dict
        if cls.attributes:
            attrs = {}
            for attr_name, attr_def in cls.attributes.items():
                attr_dict = {}
                if attr_def.range:
                    attr_dict["range"] = str(attr_def.range)
                if attr_def.required is not None:
                    attr_dict["required"] = attr_def.required
                if attr_def.multivalued is not None:
                    attr_dict["multivalued"] = attr_def.multivalued
                if attr_def.description:
                    attr_dict["description"] = str(attr_def.description)
                if attr_dict:
                    attrs[str(attr_name)] = attr_dict
            if attrs:
                class_dict["attributes"] = attrs

        # Clean extended_str objects before dumping to YAML
        clean_dict = self._clean_extended_str({str(cls.name): class_dict})

        # Add YAML section with collapsible details
        items.append(self.header(4, "YAML Definition"))
        items.append("<details>")
        items.append("<summary>Click to expand</summary>\n")
        items.append("```yaml")
        items.append(yaml.dump(clean_dict, default_flow_style=False, sort_keys=False))
        items.append("```")
        items.append("</details>\n")

        return items

    def _gather_class_relationships(self, cls: ClassDefinition) -> dict[str, Any]:
        """Gather all relationship information for a class."""
        class_refs = self.synopsis.classrefs.get(cls.name)

        # Check if there are actually any slots that reference this class
        has_references_to = class_refs is not None and any(self._references_to(class_refs, cls))

        children = set(self.get_class_children(cls.name))

        mixin_refs = self.synopsis.mixinrefs.get(cls.name)
        used_as_mixin_by = sorted(mixin_refs.classrefs) if mixin_refs else []

        # Collect range classes for ERD
        range_classes = []
        for slot_name in sorted(cls.slots):
            slot = self.schema.slots[slot_name]
            if slot.range in self.schema.classes:
                range_classes.append(slot.range)

        # Build ERD classes list
        erd_classes = []
        if class_refs is not None and class_refs.slotrefs:
            for c in sorted(class_refs.classrefs):
                if c not in children and c not in used_as_mixin_by:
                    erd_classes.append(c)
            for c in class_refs.slotrefs:
                if self.schema.slots[c].range == cls.name:
                    erd_classes.extend(self.schema.slots[c].domain_of)
        erd_classes.extend(range_classes)

        return {
            "class_refs": class_refs,
            "has_references_to": has_references_to,
            "children": children,
            "used_as_mixin_by": used_as_mixin_by,
            "erd_classes": erd_classes,
        }

    def _generate_class_diagram(self, cls: ClassDefinition, relationships: dict[str, Any]) -> list[str]:
        """Generate appropriate diagram for the class."""
        items = []
        erd_classes = relationships["erd_classes"]
        children = relationships["children"]

        if erd_classes:
            erd_gen = self._get_per_class_erd_generator()
            erd_classes.append(cls.name)
            diagram = erd_gen.serialize_classes(erd_classes, follow_references=False, max_hops=0)
            # The generator wraps the diagram in a code fence. The style line goes inside it.
            style = f"style {cls.name} {self.diagram_focus_style}"
            body = diagram.rstrip("\n")
            if body.endswith("```"):
                diagram = body[:-3].rstrip("\n") + f"\n{style}\n```\n"
            else:
                diagram = body + f"\n{style}\n"
            diagram_name = f"class_{cls.name.lower()}_erd"
            items.append(self._diagram_renderer.render(diagram, diagram_name=diagram_name))
        elif children or cls.is_a:
            items.append(self.header(4, "Local class diagram"))
            diagram_name = f"class_{cls.name.lower()}_local"
            items.append(self._diagram_renderer.render(str(self.local_class_diagram(cls)), diagram_name=diagram_name))

        return items

    def _generate_attributes_section(self, cls: ClassDefinition) -> list[str]:
        """Generate the attributes section for a class."""
        items = []
        slots_table = self.slots_table(cls)

        if slots_table:
            items.append(self.header(4, "Attributes"))
            items.append(slots_table)
        else:
            items.append(self.para("This class has no attributes"))

        return items

    def _generate_relationship_sections(self, cls: ClassDefinition, relationships: dict[str, Any]) -> list[str]:
        """Generate all relationship sections for a class."""
        items = []

        # Parents
        if cls.is_a is not None:
            items.append(self.header(4, "Parents"))
            # The whole chain, nearest parent first, each level indented under the one before
            parent = cls.is_a
            level = 0
            while parent is not None:
                parent_cls = self.schema.classes[parent]
                line = self.class_link(parent_cls, use_desc=True)
                if parent_cls.mixins:
                    # The mixins of an ancestor sit between its link and its description
                    link = self.class_link(parent_cls)
                    also = ", ".join(self.class_link(mixin) for mixin in parent_cls.mixins)
                    line = f"{link} (also {also}){line[len(link) :]}"
                if self.uris:
                    curie = parent_cls.class_uri or self.namespaces.uri_or_curie_for(
                        str(self.namespaces._base), camelcase(parent_cls.name)
                    )
                    line += f" ({self._curie_link(curie)})"
                items.append(self.bullet(line, level))
                parent = parent_cls.is_a
                level += 1

        # Children
        if relationships["children"]:
            items.append(self.header(4, "Children"))
            self.list_children(relationships["children"], items)

        # Uses (mixins)
        if cls.mixins:
            items.append(self.header(4, "Uses"))
            for mixin in sorted(cls.mixins):
                items.append(self.bullet(f" mixin: {self.class_link(mixin, use_desc=True)}"))

        # Used as mixin by
        if relationships["used_as_mixin_by"]:
            items.append(self.header(4, "Used as mixin by"))
            for mixin in relationships["used_as_mixin_by"]:
                items.append(self.bullet(f"{self.class_link(mixin, use_desc=True)}"))

        # Referenced by
        if relationships["has_references_to"]:
            items.append(self.header(4, "Referenced by:"))
            self.list_classes(relationships["class_refs"], cls, items)

        return items

    def slots_table(self, cls: ClassDefinition) -> str | None:
        """Generate a markdown table of class attributes/slots including inherited ones."""
        all_slots = self._collect_all_class_slots(cls)
        if not all_slots:
            return None

        attributes = []

        for slot in all_slots:
            # Determine slot source for styling
            source_info = self._get_slot_source(slot, cls)

            # Create link to slot in comprehensive slots table
            slot_link_text = self._slots_table_link(slot, cls)

            # Slots that come from a parent class or a mixin go in a section of their own
            origin = self._slot_origin_class(slot, cls)
            group = None
            narrowing = None
            if origin and origin != cls.name:
                group = ("mixin" if self._schema_view.get_class(origin).mixin else "inherited", origin)
                narrowing = self._slot_narrowing(slot, cls, origin)

            # Add source styling (inherited, from mixin, etc.)
            if source_info["source"] == "parent":
                name_display = f"*{slot_link_text}*"
            elif source_info["source"] == "mixin":
                name_display = f"_{slot_link_text}_"
            else:
                name_display = f"**{slot_link_text}**"
            if narrowing:
                name_display += f" *({narrowing})*"

            attributes.append(
                {
                    "Name": name_display,
                    "Cardinality:": self.predicate_cardinality(slot),
                    "Type": self.class_type_link(slot.range),
                    "Description": slot.description if slot.description else "",
                    "_slot_name": slot.name,  # Keep original name for sorting
                    "_group": group,
                }
            )

        # Sort so that priority slots come first, then alphabetically within each group
        attributes.sort(key=self._create_slot_sort_key(cls))

        # The class's own attributes first. Then a subheader row per parent class, nearest first, followed
        # by the attributes inherited from it. Then the same for each mixin.
        rows = [attr for attr in attributes if not attr["_group"]]
        ancestors = self._schema_view.class_ancestors(cls.name)
        for kind, label in (("inherited", "Inherited from"), ("mixin", "Mixin")):
            for ancestor in ancestors:
                group_rows = [attr for attr in attributes if attr["_group"] == (kind, ancestor)]
                if group_rows:
                    rows.append(
                        {
                            # &nbsp; keeps the label and the class name on one line in a narrow first column
                            "Name": f"**{label}:&nbsp;{self.class_link(ancestor)}**",
                            "Cardinality:": "",
                            "Type": "",
                            "Description": "",
                        }
                    )
                    rows.extend(group_rows)

        # Remove the private fields before creating table
        for row in rows:
            row.pop("_slot_name", None)
            row.pop("_group", None)

        return MarkdownTable(rows).get_markdown()

    def _get_full_erd_generator(self) -> ERDiagramGenerator:
        """Return a cached ``ERDiagramGenerator`` configured for the top-level
        schema-wide ERD (and per-component ERDs).

        ``ERDiagramGenerator.__post_init__`` re-parses the schema YAML and
        builds a fresh ``SchemaView`` on every instantiation, so creating a
        new instance per call scales as O(classes * schema_size). Caching a
        single instance per configuration is safe because
        ``serialize`` / ``serialize_classes`` build a brand-new ``ERDiagram``
        on each invocation and do not mutate instance state.
        """
        if not hasattr(self, "_full_erd_generator"):
            self._full_erd_generator = ERDiagramGenerator(
                self.schema_location,
                exclude_abstract_classes=True,
                exclude_attributes=False,
                # A structural diagram starts at the `tree_root` class. An abstract root is
                # excluded, which leaves the diagram empty.
                structural=False,
                exclude_slots=self.erd_exclude_slots,
            )
        return self._full_erd_generator

    def _get_per_class_erd_generator(self) -> ERDiagramGenerator:
        """Return a cached ``ERDiagramGenerator`` configured for per-class
        diagrams (no attributes, non-structural). See ``_get_full_erd_generator``
        for the caching rationale."""
        if not hasattr(self, "_per_class_erd_generator"):
            self._per_class_erd_generator = ERDiagramGenerator(
                self.schema_location, exclude_attributes=True, structural=False
            )
        return self._per_class_erd_generator

    def _collect_all_class_slots(self, cls: ClassDefinition) -> list[SlotDefinition]:
        """Collect all slots for a class using SchemaView, handling inheritance and slot_usage."""
        # Use SchemaView to get the canonical set of induced slots for this class
        # This automatically handles inheritance, mixins, and deduplication

        if not hasattr(self, "_schema_view"):
            self._schema_view = SchemaView(self.schema_location)

        # Track which slots we've already processed to avoid duplicates
        processed_slots = {}  # slot_name -> SlotDefinition

        # First, process regular induced slots
        induced_slots = self._schema_view.class_induced_slots(cls.name)
        for slot in induced_slots:
            processed_slots[slot.name] = slot

        # Also process slots defined in slot_usage (which may not appear in induced_slots)
        # This includes slot_usage from the current class and all ancestors
        slot_usage_to_check = set()

        # Collect slot_usage from current class
        if cls.slot_usage:
            slot_usage_to_check.update(cls.slot_usage.keys())

        # Collect slot_usage from all ancestor classes
        if cls.is_a:
            current = cls.is_a
            while current:
                parent_cls = self.schema.classes.get(current)
                if parent_cls:
                    if parent_cls.slot_usage:
                        slot_usage_to_check.update(parent_cls.slot_usage.keys())
                    current = parent_cls.is_a
                else:
                    break

        # Process all slot_usage entries
        for slot_name in slot_usage_to_check:
            if slot_name not in processed_slots:
                # Get the induced slot to get the properly overridden properties
                try:
                    slot = self._schema_view.induced_slot(slot_name, cls.name)
                    processed_slots[slot_name] = slot
                except Exception:
                    # Slot might not exist, skip it
                    pass

        return list(processed_slots.values())

    def _get_slot_source(self, slot: SlotDefinition, cls: ClassDefinition) -> dict[str, Any]:
        """Determine slot source: own, mixin, or inherited."""
        if not hasattr(self, "_schema_view"):
            self._schema_view = SchemaView(self.schema_location)

        # Use SchemaView to determine slot ownership
        slot_definition = self._schema_view.induced_slot(slot.name, cls.name)

        # Check if it's directly defined in this class
        # A slot is "own" if this class is in its domain_of
        if cls.name in slot_definition.domain_of:
            return {"type": "own", "source": cls.name}

        # Check if it's a direct attribute of this class
        if cls.attributes and slot.name in cls.attributes:
            return {"type": "own", "source": cls.name}

        # Check if it's in this class's slot_usage (which means it's customized for this class)
        if cls.slot_usage and slot.name in cls.slot_usage:
            return {"type": "own", "source": cls.name}

        # Use SchemaView to get all ancestors (mixins + inheritance chain)
        ancestors = []

        # Add mixins first
        if cls.mixins:
            ancestors.extend(cls.mixins)

        # Add inheritance chain
        if cls.is_a:
            inheritance_chain = []
            current = cls.is_a
            while current:
                inheritance_chain.append(current)
                parent_cls = self.schema.classes.get(current)
                current = parent_cls.is_a if parent_cls else None
            ancestors.extend(inheritance_chain)

        # Check each ancestor to find the source
        for ancestor_name in ancestors:
            ancestor_cls = self.schema.classes.get(ancestor_name)
            if ancestor_cls:
                # Check if slot is defined in this ancestor
                if ancestor_name in slot_definition.domain_of:
                    # Determine if this ancestor is a mixin or inheritance
                    if ancestor_name in (cls.mixins or []):
                        return {"type": "mixin", "source": ancestor_name}
                    else:
                        return {"type": "inherited", "source": ancestor_name}

                # Check if it's a direct attribute of this ancestor
                if ancestor_cls.attributes and slot.name in ancestor_cls.attributes:
                    if ancestor_name in (cls.mixins or []):
                        return {"type": "mixin", "source": ancestor_name}
                    else:
                        return {"type": "inherited", "source": ancestor_name}

                # Check if it's in this ancestor's slot_usage
                if ancestor_cls.slot_usage and slot.name in ancestor_cls.slot_usage:
                    if ancestor_name in (cls.mixins or []):
                        return {"type": "mixin", "source": ancestor_name}
                    else:
                        return {"type": "inherited", "source": ancestor_name}

        return {"type": "unknown", "source": "unknown"}

    def _schema_slot_name(self, slot: SlotDefinition, cls: ClassDefinition) -> str:
        """Return the name of the slot behind an induced slot in ``self.schema``.

        ``self.schema`` stores each attribute as ``<class>__<attribute>`` with the attribute name as alias,
        while SchemaView names it by the attribute alone.
        """
        if not hasattr(self, "_attribute_slot_names"):
            self._attribute_slot_names = {
                (s.owner, s.alias): name for name, s in self.schema.slots.items() if s.owner and s.alias
            }
        if not hasattr(self, "_schema_view"):
            self._schema_view = SchemaView(self.schema_location)
        # class_ancestors starts with the class itself, so the nearest definition wins
        for ancestor in self._schema_view.class_ancestors(cls.name):
            name = self._attribute_slot_names.get((ancestor, slot.name))
            if name:
                return name
        return slot.name

    def _slot_origin_class(self, slot: SlotDefinition, cls: ClassDefinition) -> str | None:
        """Return the nearest class in the ancestry of ``cls`` (itself first) that declares the slot.

        A ``slot_usage`` does not count, on ``cls`` or on a class in between: it narrows the slot,
        and the slot still comes from the class that declares it.
        """
        if not hasattr(self, "_schema_view"):
            self._schema_view = SchemaView(self.schema_location)
        for ancestor in self._schema_view.class_ancestors(cls.name):
            declared = self._schema_view.get_class(ancestor)
            if slot.name in (declared.attributes or {}) or slot.name in (declared.slots or []):
                return ancestor
        return None

    def _slot_narrowing(self, slot: SlotDefinition, cls: ClassDefinition, origin: str) -> str | None:
        """Describe how ``slot_usage`` narrows a slot that ``cls`` inherits from ``origin``.

        Each change names the class that made it, unless that class is ``cls`` itself.
        """
        ancestors = self._schema_view.class_ancestors(cls.name)
        if origin not in ancestors:
            return None
        # From the class just below the origin down to cls
        chain = list(reversed(ancestors[: ancestors.index(origin)]))
        narrowers = [name for name in chain if slot.name in (self._schema_view.get_class(name).slot_usage or {})]
        if not narrowers:
            return None

        def by(name: str) -> str:
            return "" if name == cls.name else f" by {self.class_link(name)}"

        previous = self._schema_view.induced_slot(slot.name, origin)
        required_by = range_by = None
        for name in chain:
            current = self._schema_view.induced_slot(slot.name, name)
            if current.required and not previous.required:
                required_by = name
            if current.range != previous.range:
                range_by = name
            previous = current
        changes = []
        if required_by:
            changes.append(f"as required{by(required_by)}")
        if range_by:
            changes.append(f"to {slot.range}{by(range_by)}")
        if changes:
            return "narrowed " + ", ".join(changes)
        return f"refined{by(narrowers[-1])}"

    def _slot_anchor(self, name: str) -> str:
        """Return the anchor of a slot row.

        The prefix keeps it apart from the anchor of a class or enum of the same name.
        """
        return "slot-" + (name.lower() if self.anchor_style == "mkdocs" else camelcase(name))

    def _slots_table_link(self, slot: SlotDefinition, cls: ClassDefinition) -> str:
        """Link a class's slot to its row in the Slots table."""
        target = self._schema_slot_name(slot, cls)
        return f"[{slot.name}](#{self._slot_anchor(target)})"

    def _create_slot_sort_key(self, cls: ClassDefinition) -> Callable[[dict], tuple]:
        """Create sort key for slots: priority (id/name/description), then source, rank, alphabetical."""
        priority_slots = ["id", "name", "description"]

        def sort_key(attr):
            slot_name = attr["_slot_name"]
            slot = next((s for s in self._collect_all_class_slots(cls) if s.name == slot_name), None)

            if not slot:
                return (99, 0, float("inf"), slot_name)  # Unknown slots go last

            # Primary sort by priority slots (id, name, description first)
            if slot_name in priority_slots:
                primary_sort = priority_slots.index(slot_name)
            else:
                primary_sort = len(priority_slots)  # Non-priority slots come after

            source_info = self._get_slot_source(slot, cls)
            source_type = source_info["type"]

            # Secondary sort by source type: inherited (parents) -> mixins -> own
            if source_type == "inherited":
                secondary_sort = 0
            elif source_type == "mixin":
                secondary_sort = 1
            elif source_type == "own":
                secondary_sort = 2
            else:
                secondary_sort = 3  # unknown

            # Tertiary sort by rank (if exists)
            rank = getattr(slot, "rank", None)
            rank_value = rank if rank is not None else float("inf")

            # Quaternary sort alphabetically
            alphabetical_sort = slot_name

            return (primary_sort, secondary_sort, rank_value, alphabetical_sort)

        return sort_key

    def get_class_children(self, class_name: str) -> set[ClassDefinitionName]:
        """Get all direct children of a class."""
        if class_name in self.synopsis.classrefs:
            isa_refs = self.synopsis.isarefs.get(class_name)
            if isa_refs and isa_refs.classrefs:
                return isa_refs.classrefs
        return set()

    def list_children(self, class_refs: set[str], items: list[str]) -> None:
        """Add child class references to the items list."""
        for cls in sorted(class_refs):
            items.append(self.bullet(f"{self.class_link(cls, use_desc=True)}"))

    def _induced_range(self, slot: SlotDefinition, domain: str) -> str | None:
        """Return the range that a slot of ``self.schema`` has on the class ``domain``.

        A ``slot_usage`` of the class or of one of its ancestors may narrow the declared range.
        ``self.schema`` names a slot_usage copy ``<class>_<slot>`` and an attribute ``<class>__<attribute>``,
        while SchemaView knows both by the plain name.
        """
        if not hasattr(self, "_schema_view"):
            self._schema_view = SchemaView(self.schema_location)
        class_slots = self._schema_view.class_slots(domain)
        for name in (slot.usage_slot_name, slot.name, slot.alias):
            if name in class_slots:
                return self._schema_view.induced_slot(name, domain).range
        return slot.range

    def _references_to(self, class_refs: References, cls: ClassDefinition) -> Iterator[tuple[SlotDefinition, str]]:
        """Yield each slot and referring class whose slot, as induced on that class, has ``cls`` as range."""
        for slot_name in sorted(class_refs.slotrefs):
            slot = self.schema.slots[slot_name]
            if slot.range == cls.name:
                for domain in sorted(slot.domain_of):
                    if self._induced_range(slot, domain) == cls.name:
                        yield slot, domain

    def list_classes(self, class_refs: References, cls: ClassDefinition, items: list[str]) -> None:
        """Add class references to the items list."""
        # A slot and its slot_usage copy name the same reference, so each line is written once
        seen: set[str] = set()
        for slot, domain in self._references_to(class_refs, cls):
            # Strip class name prefix from slot name for cleaner display
            # e.g., "Enumeration_default" -> "default"
            slot_display_name = slot.name
            if "_" in slot.name:
                # Check if it starts with the domain class name
                prefix = domain + "_"
                if slot.name.startswith(prefix):
                    slot_display_name = slot.name[len(prefix) :]

            line = self.bullet(
                f" **{self.class_link(domain)}** : {slot_display_name}{self.predicate_cardinality(slot)} "
            )
            if line not in seen:
                seen.add(line)
                items.append(line)

    def visit_subset(self, subset: SubsetDefinition) -> str | None:
        # TODO: Implement subset documentation generation
        return None

    def element_header(self, obj: Element, name: str, curie: str, uri: str) -> str:
        header_label = f"~~{name}~~ _(deprecated)_" if obj.deprecated else f"{name}"
        out = self.header(3, header_label)

        out += self.para(be(obj.description))

        # Also include comments if present
        if hasattr(obj, "comments") and obj.comments:
            for comment in obj.comments:
                # Remove ^^rdf:HTML and similar type annotations
                comment_text = re.sub(r"\^\^[\w:]+$", "", comment).strip()
                out += self.para(be(comment_text))

        if self.uris:
            for line in self._uri_lines(obj, curie):
                out += self.para(line)
        return out

    def _curie_link(self, curie: str) -> str:
        """A markdown link from a CURIE to its expanded URI, or the bare text when it does not expand."""
        try:
            uri = self.namespaces.uri_for(curie)
        except ValueError:
            return str(curie)
        return f"[{curie}]({uri})"

    def _uri_lines(self, obj: Element, default_curie: str | None = None) -> list[str]:
        """The URI of an element and its mappings, one line per mapping kind."""
        own = next((getattr(obj, a, None) for a in _URI_ATTRIBUTES if getattr(obj, a, None)), default_curie)
        lines = [f"URI: {self._curie_link(own)}"] if own else []
        for attribute, label in _MAPPING_KINDS:
            # The schema loader repeats an element's own URI in its mappings.
            values = [v for v in getattr(obj, attribute, None) or [] if v != own]
            if values:
                lines.append(f"{label}: " + ", ".join(self._curie_link(v) for v in values))
        return lines

    def is_secondary_ref(self, en: str) -> bool:
        """Check if element is in the neighborhood of requested classes."""
        if not self.gen_classes:
            return True
        elif en in self.schema.classes:
            return en in self.gen_classes_neighborhood.classrefs
        elif en in self.schema.slots:
            return en in self.gen_classes_neighborhood.slotrefs
        elif en in self.schema.types:
            return en in self.gen_classes_neighborhood.typerefs
        else:
            return True

    # --
    # FORMATTING
    # --
    @staticmethod
    def predicate_cardinality(slot: SlotDefinition) -> str:
        """Emit cardinality for a suffix on a predicate"""
        if slot.multivalued:
            card_str = "1..\\*" if slot.required else "0..\\*"
        else:
            card_str = "1..1" if slot.required else "0..1"
        return f"  <sub>{card_str}</sub>"

    @staticmethod
    def anchor(id_: str) -> str:
        return f'<a name="{id_}">'

    @staticmethod
    def anchorend() -> str:
        return "</a>"

    def header(self, level: int, txt: str) -> str:
        txt = self.get_metamodel_slot_name(txt)
        return f"\n{'#' * level} {txt}\n"

    @staticmethod
    def para(txt: str) -> str:
        return f"\n{txt}\n"

    @staticmethod
    def bullet(txt: str, level: int = 0) -> str:
        return f"{'    ' * level} * {txt}"

    def frontmatter(self, thingtype: str, layout: str = "default") -> str:
        return self.header(1, thingtype)
        # print(f'---\nlayout: {layout}\n---\n')

    def bbin(self, obj: Element) -> str:
        """Boldify built-in types."""
        return obj.name if isinstance(obj, Element) else f"**{obj}**" if obj in self.synopsis.typebases else obj

    def desc_for(self, obj: Element, doing_descs: bool) -> str:
        """Return description if unique (different from parent), empty string otherwise."""
        if obj.description and doing_descs:
            if isinstance(obj, SlotDefinition) and obj.is_a:
                parent = self.schema.slots[obj.is_a]
            elif isinstance(obj, ClassDefinition) and obj.is_a:
                parent = self.schema.classes[obj.is_a]
            else:
                parent = None
            return "" if parent and obj.description == parent.description else obj.description
        return ""

    def _link(
        self,
        obj: Element | None,
        *,
        after_link: str = None,
        use_desc: bool = False,
        add_subset: bool = True,
    ) -> str:
        """Create a markdown link to the element."""

        def make_anchor(name: str) -> str:
            if self.anchor_style == "mkdocs":
                return name.lower()
            else:
                return camelcase(name)

        nl = "\n"
        if obj is None or not self.is_secondary_ref(obj.name):
            return self.bbin(obj)
        if isinstance(obj, TypeDefinition):
            link_name = camelcase(obj.name)
            link_ref = f"types/{link_name}" if not self.no_types_dir else f"{link_name}"
        elif isinstance(obj, ClassDefinition):
            link_name = camelcase(obj.name)
            link_ref = make_anchor(link_name)
        elif isinstance(obj, SlotDefinition):
            link_name = obj.name
            link_ref = self._slot_anchor(obj.name)
        elif isinstance(obj, EnumDefinition):
            link_name = camelcase(obj.name)
            link_ref = make_anchor(link_name)
        elif isinstance(obj, SubsetDefinition):
            link_name = camelcase(obj.name)
            link_ref = make_anchor(link_name)
        else:
            link_name = obj.name
            link_ref = link_name
        desc = self.desc_for(obj, use_desc)
        return (
            f"[{link_name}]"
            f"(#{link_ref})" + (f" {after_link} " if after_link else "") + (f" - {desc.split(nl)[0]}" if desc else "")
        )

    def type_link(
        self,
        ref: str | TypeDefinition | None,
        *,
        after_link: str = None,
        use_desc: bool = False,
        add_subset: bool = True,
    ) -> str:
        return ref

    def slot_link(
        self,
        ref: str | SlotDefinition | None,
        *,
        after_link: str = None,
        use_desc: bool = False,
        add_subset: bool = True,
    ) -> str:
        return self._link(
            self.schema.slots[ref] if isinstance(ref, str) else ref,
            after_link=after_link,
            use_desc=use_desc,
            add_subset=add_subset,
        )

    def class_link(
        self,
        ref: str | ClassDefinition | None,
        *,
        after_link: str = None,
        use_desc: bool = False,
        add_subset: bool = True,
    ) -> str:
        return self._link(
            self.schema.classes[ref] if isinstance(ref, str) else ref,
            after_link=after_link,
            use_desc=use_desc,
            add_subset=add_subset,
        )

    def class_type_link(
        self,
        ref: str | ClassDefinition | TypeDefinition | EnumDefinition | None,
        *,
        after_link: str = None,
        use_desc: bool = False,
        add_subset: bool = True,
    ) -> str:
        if isinstance(ref, ClassDefinition):
            return self.class_link(ref, after_link=after_link, use_desc=use_desc, add_subset=add_subset)
        elif isinstance(ref, TypeDefinition):
            return self.type_link(ref, after_link=after_link, use_desc=use_desc, add_subset=add_subset)
        elif isinstance(ref, EnumDefinition):
            return self.type_link(ref, after_link=after_link, use_desc=use_desc, add_subset=add_subset)
        elif ref in self.schema.classes:
            return self.class_link(ref, after_link=after_link, use_desc=use_desc, add_subset=add_subset)
        elif ref in self.schema.enums:
            return self.enum_link(ref, after_link=after_link, use_desc=use_desc, add_subset=add_subset)
        else:
            return self.type_link(ref, after_link=after_link, use_desc=use_desc, add_subset=add_subset)

    def enum_link(
        self,
        ref: str | EnumDefinition | None,
        *,
        after_link: str = None,
        use_desc: bool = False,
        add_subset: bool = True,
    ) -> str:
        return self._link(
            self.schema.enums[ref] if isinstance(ref, str) else ref,
            after_link=after_link,
            use_desc=use_desc,
            add_subset=add_subset,
        )

    def subset_link(
        self,
        ref: str | SubsetDefinition | None,
        *,
        after_link: str = None,
        use_desc: bool = False,
    ) -> str:
        return self._link(
            self.schema.subsets[ref] if isinstance(ref, str) else ref,
            after_link=after_link,
            use_desc=use_desc,
        )


def pad_heading(text: str) -> str:
    """Add an extra newline to a non-top-level header that doesn't have one preceding it"""
    return re.sub(r"(?<!\n)\n##", "\n\n##", text)


@shared_arguments(MarkdownDataDictGen)
@click.command()
@click.option("--classes", "-c", multiple=True, help="Class(es) to emit")
@click.option(
    "--anchor-style",
    type=click.Choice(["mkdocs", "confluence"], case_sensitive=False),
    default="confluence",
    help="Choose anchor style: 'mkdocs' for lowercase markdown link anchors, 'confluence' to keep as is",
)
@click.option(
    "--separate-erd-components/--single-erd",
    default=True,
    help="Generate separate ERD diagrams for each connected component (default: True)",
)
@click.option(
    "--omit-standalone-classes",
    is_flag=True,
    default=False,
    help="Omit standalone classes (classes with no relationships) from ERD diagrams",
)
@click.option(
    "--debug",
    is_flag=True,
    default=False,
    help="Include YAML class definitions in the output for debugging",
)
@click.option(
    "--kroki-server",
    type=str,
    default=None,
    help="URL of Kroki server to render diagrams as SVG (e.g., http://localhost:8000)",
)
@click.option(
    "--diagram-dir",
    type=str,
    default=None,
    help="Directory to save diagram files (requires --kroki-server). "
    "Diagrams will be saved as SVG files and referenced in markdown.",
)
@click.option(
    "--pretty-format-svg",
    is_flag=True,
    default=False,
    help="Pretty-format SVG files with proper HTML-style indentation (2 spaces). "
    "Makes SVGs more readable but increases file size.",
)
@click.option(
    "--erd-legend",
    is_flag=True,
    default=False,
    help="Add a legend that explains the connector shapes of the class diagram and the ERD diagrams",
)
@click.option(
    "--erd-exclude-slots",
    multiple=True,
    help="Slot names to exclude from ERD diagrams (can be repeated)",
)
@click.option(
    "--uris",
    is_flag=True,
    default=False,
    help="Show the URI and the mappings of each class, enum and slot",
)
@click.option(
    "--diagram-theme-vars",
    type=click.Path(exists=True, dir_okay=False),
    default=None,
    help="Path to a JSON or YAML file of Mermaid theme variables (e.g. primaryColor), emitted as a "
    "%%{init}%% directive with theme base on every diagram. Off by default.",
)
@click.option(
    "--diagram-dark-theme-vars",
    type=click.Path(exists=True, dir_okay=False),
    default=None,
    help="Mermaid themeVariables for a dark colour scheme. Each diagram file gets a second *_dark.svg, and the "
    "image links end in #only-light and #only-dark (Material for MkDocs). Needs --kroki-server and --diagram-dir.",
)
@click.option(
    "--diagram-focus-style",
    type=str,
    default=_FOCUS_STYLE,
    help=f"Mermaid style string applied to the focused class in a per-class diagram (default: {_FOCUS_STYLE!r}).",
)
@click.option(
    "--group-by-source",
    is_flag=True,
    default=False,
    help="Group classes and enums under a section for each schema that defines them, in import order",
)
@click.option(
    "--erd-per-section",
    is_flag=True,
    default=False,
    help="With --group-by-source: draw an ERD in each section, of its classes and the classes their slots point at",
)
@click.option(
    "--source-order",
    type=str,
    default=None,
    help="With --group-by-source: comma-separated schema names; these sections come first, in this order, "
    "and the rest follow in import order",
)
@click.version_option(__version__, "-V", "--version")
def cli(yamlfile, **kwargs):
    """Generate markdown documentation of a LinkML model"""
    gen = MarkdownDataDictGen(yamlfile, **kwargs)
    print(gen.serialize(**kwargs))


if __name__ == "__main__":
    cli()
