"""Tests for the markdown data dictionary generator."""

import json
import os
from textwrap import dedent
from unittest.mock import MagicMock, patch

import pytest
import yaml

from linkml.generators import markdowndatadictgen as mdd_module
from linkml.generators.markdowndatadictgen import (
    _FOCUS_STYLE,
    DiagramRenderer,
    MarkdownDataDictGen,
    MarkdownTable,
    SvgCache,
)


def test_markdown_table_empty():
    """Test that MarkdownTable returns empty string for empty data."""
    table = MarkdownTable([])
    assert table.get_markdown() == ""


def test_svg_cache_short_hash(tmp_path):
    """Test SvgCache handles short hashes with fallback logic."""
    cache = SvgCache(str(tmp_path))
    # Short hash (less than 4 chars) triggers fallback
    result = cache.get_cache_path("abc")
    assert result is not None
    abs_path, rel_path = result
    # Use os.path.join for platform-independent path comparison
    assert os.path.join("abc", "00", "abc.svg") in abs_path
    # rel_path always uses forward slashes (URL-style for markdown)
    assert rel_path == ".kroki-cache/abc/00/abc.svg"


def test_diagram_renderer_kroki_failure():
    """Test DiagramRenderer falls back to mermaid code block when Kroki fails."""
    renderer = DiagramRenderer(kroki_server="http://invalid.server.test:12345")
    result = renderer.render("classDiagram\nA --> B", diagram_name="test")
    # Should fall back to mermaid code block
    assert result.startswith("```mermaid")
    assert "classDiagram" in result
    assert "A --> B" in result


def test_diagram_renderer_large_diagram_post(tmp_path):
    """Test DiagramRenderer uses POST for large diagrams (>1KB)."""
    # Create a diagram source larger than 1KB
    large_source = "classDiagram\n" + "\n".join([f"Class{i} --> Class{i + 1}" for i in range(200)])
    assert len(large_source.encode("utf-8")) > 1024  # Verify it's > 1KB

    # Mock the urlopen to avoid network call
    mock_response = MagicMock()
    mock_response.read.return_value = b"<svg>mocked</svg>"
    mock_response.__enter__ = MagicMock(return_value=mock_response)
    mock_response.__exit__ = MagicMock(return_value=False)

    # Use tmp_path to ensure no cache interference
    with patch("urllib.request.urlopen", return_value=mock_response) as mock_urlopen:
        renderer = DiagramRenderer(kroki_server="https://kroki.io", diagram_dir=str(tmp_path))
        result = renderer.render(large_source, diagram_name="large_test")

        # Verify POST was used (check the request method)
        mock_urlopen.assert_called_once()
        request = mock_urlopen.call_args[0][0]
        assert request.method == "POST"
        assert "large_test" in result  # Returns image reference when diagram_dir is set


def test_format_svg_keeps_foreign_object_content_verbatim():
    """Pretty-formatting indents the SVG but leaves the HTML inside foreignObject unchanged."""
    label = (
        '<div xmlns="http://www.w3.org/1999/xhtml" style="white-space: break-spaces;">'
        '<span class="nodeLabel"><p>MeasuredQuantity</p></span></div>'
    )
    box = f'<foreignObject width="10" height="24">{label}</foreignObject>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg"><g>{box}</g></svg>'

    result = DiagramRenderer(pretty_format=True).format_svg(svg)

    assert f">{label}</foreignObject>" in result
    assert "\n  <g>" in result


ATTRIBUTE_SCHEMA = """
id: https://example.org/attribute-links
name: attribute_links
prefixes:
  linkml: https://w3id.org/linkml/
  ex: https://example.org/
default_prefix: ex
imports:
  - linkml:types
default_range: string
classes:
  Person:
    attributes:
      name:
        required: true
  Pet:
    attributes:
      name:
        required: true
"""


def test_attribute_links_point_to_slots_table_anchors(tmp_path):
    """Attribute links target the slot anchor; identical attributes share one row."""
    schema_path = tmp_path / "attribute_links.yaml"
    schema_path.write_text(ATTRIBUTE_SCHEMA)

    output = MarkdownDataDictGen(str(schema_path)).serialize()

    # The Slots table names each attribute slot <class>__<attribute> and anchors it that way.
    assert '<a id="slot-person__name"></a>' in output
    assert '<a id="slot-pet__name"></a>' in output
    # Identical attributes share one row that carries both anchors.
    assert '<a id="slot-person__name"></a><a id="slot-pet__name"></a>**name**' in output
    assert "**person__name**" not in output
    # Each class links its own attribute to that anchor, never to the bare attribute name.
    assert "[name](#slot-person__name)" in output
    assert "[name](#slot-pet__name)" in output
    assert "(#name)" not in output

    person_row = next(line for line in output.splitlines() if line.startswith('| <a id="slot-person__name">'))
    assert "[Person](#person)" in person_row
    assert "[Pet](#pet)" in person_row


MIXIN_SCHEMA = """
id: https://example.org/mixin-links
name: mixin_links
prefixes:
  linkml: https://w3id.org/linkml/
  ex: https://example.org/
default_prefix: ex
imports:
  - linkml:types
default_range: string
classes:
  Timestamped:
    mixin: true
    attributes:
      created_at: {}
  Base:
    mixins: [Timestamped]
    attributes:
      code: {}
  Child:
    is_a: Base
    attributes:
      extra: {}
"""


def test_attribute_of_ancestor_mixin_links_to_slots_table_anchor(tmp_path):
    """A subclass links an attribute it gets from its parent's mixin to the mixin's slot row."""
    schema_path = tmp_path / "mixin_links.yaml"
    schema_path.write_text(MIXIN_SCHEMA)

    output = MarkdownDataDictGen(str(schema_path)).serialize()

    assert '<a id="slot-timestamped__created_at"></a>' in output
    assert "[created_at](#slot-timestamped__created_at)" in output
    assert "(#created_at)" not in output
    row_start = '| <a id="slot-timestamped__created_at">'
    created_at_row = next(line for line in output.splitlines() if line.startswith(row_start))
    assert "[Child](#child)" in created_at_row


def test_attributes_are_grouped_as_own_then_inherited_then_mixin(tmp_path):
    """Own attributes come first, then each parent's under "Inherited from", then each mixin's under "Mixin"."""
    schema_path = tmp_path / "mixin_links.yaml"
    schema_path.write_text(MIXIN_SCHEMA)

    output = MarkdownDataDictGen(str(schema_path)).serialize()

    section = output.split("### Child\n", 1)[1].split("\n### ", 1)[0]
    rows = [line for line in section.splitlines() if line.startswith("| ")]
    header = rows.index("| Name | Cardinality: | Type | Description |")
    names = [row.split(" | ")[0].removeprefix("| ") for row in rows[header + 2 :]]

    assert "[extra](#slot-child__extra)" in names[0]
    assert names[1] == "**Inherited from:&nbsp;[Base](#base)**"
    assert "[code](#slot-base__code)" in names[2]
    assert names[3] == "**Mixin:&nbsp;[Timestamped](#timestamped)**"
    assert "[created_at](#slot-timestamped__created_at)" in names[4]
    assert len(names) == 5


@pytest.mark.network
@pytest.mark.kroki
def test_datadict_personinfo(input_path, snapshot):
    """Test generating data dictionary for personinfo schema."""
    schema = str(input_path("personinfo.yaml"))
    figs_dir = snapshot("markdowndatadict_personinfo.md").path.parent / "figs"
    cache_file = figs_dir / ".kroki-cache/71/4f" / "89dfe883b5f4071e149747a2fd1be257cd2bd6962ee62f7e07ab7202d299.svg"

    # Remove cached SVG to force fresh generation from Kroki
    try:
        cache_file.unlink()
    except FileNotFoundError:
        pass  # File doesn't exist, nothing to clean up

    try:
        gen = MarkdownDataDictGen(
            schema, debug=True, pretty_format_svg=True, kroki_server="https://kroki.io", diagram_dir=figs_dir
        )
        generated = gen.serialize()
        assert generated == snapshot("markdowndatadict_personinfo.md")
    finally:
        # Clean up generated cache file
        try:
            cache_file.unlink()
        except FileNotFoundError:
            pass  # File wasn't created, nothing to clean up


def test_datadict_kitchensink(kitchen_sink_path, snapshot):
    """Test generating data dictionary for kitchen sink schema."""
    gen = MarkdownDataDictGen(kitchen_sink_path)
    generated = gen.serialize()
    assert generated == snapshot("markdowndatadict_kitchen_sink.md")


def test_connected_components_detection(input_path):
    """Test detection of connected components for ERD diagrams.

    Connected components are groups of non-abstract classes connected through
    slot relationships (range references to other classes).
    """
    schema = str(input_path("connected_components_test.yaml"))
    gen = MarkdownDataDictGen(schema)

    # Test the private method directly
    connected_components, base_classes, standalone_classes = gen._detect_erd_connected_components()

    # Convert components to sets for easier comparison
    component_sets = [set(comp) for comp in connected_components]

    # Component 1: Person-related classes connected via slot ranges
    person_component = {"Person", "Address", "Employment", "Company"}
    assert person_component in component_sets, f"Person component {person_component} not found in {component_sets}"

    # Component 2: Medical-related classes (separate connected component)
    medical_component = {"Patient", "MedicalRecord", "Diagnosis"}
    assert medical_component in component_sets, f"Medical component {medical_component} not found in {component_sets}"

    # Component 3: PersonWithBase-related - Dog connects via owner->PersonWithBase->contact->ContactInfo
    dog_component = {"PersonWithBase", "ContactInfo", "Dog"}
    assert dog_component in component_sets, f"Dog component {dog_component} not found in {component_sets}"

    # Should have exactly 3 connected components
    assert len(connected_components) == 3, f"Expected 3 connected components, got {len(connected_components)}"


def test_erd_diagram_sections(input_path):
    """Test that ERD diagrams are properly sectioned by component type."""
    schema = str(input_path("connected_components_test.yaml"))
    gen = MarkdownDataDictGen(schema, separate_erd_components=True, omit_standalone_classes=False)

    output = gen.serialize()

    # Should have multiple ERD diagram sections
    assert "## ERD Diagrams" in output, "Should have multiple ERD diagram sections"
    assert "### Component 1" in output, "Should have Component 1 section"
    assert "### Component 2" in output, "Should have Component 2 section"
    assert "### Component 3" in output, "Should have Component 3 section"

    # Should have base classes section (the implementation includes many classes here)
    assert "## Base Classes" in output, "Should have Base Classes section"

    # Check that some expected class documentation is present
    assert "### Person" in output, "Should have Person class section"
    assert "### Dog" in output, "Should have Dog class section"


def test_omit_standalone_classes_option(input_path):
    """Test that --omit-standalone-classes hides both base and standalone classes."""
    schema = str(input_path("connected_components_test.yaml"))
    gen = MarkdownDataDictGen(schema, separate_erd_components=True, omit_standalone_classes=True)

    output = gen.serialize()

    # Should have ERD diagrams for components
    assert "## ERD Diagrams" in output or "## ERD Diagram" in output, "Should have ERD diagram sections"

    # Should NOT have base classes or standalone classes sections
    assert "## Base Classes" not in output, "Should not have Base Classes section when omitted"
    assert "## Standalone Classes" not in output, "Should not have Standalone Classes section when omitted"


def test_single_erd_option(input_path):
    """Test that --single-erd produces one large ERD diagram."""
    schema = str(input_path("connected_components_test.yaml"))
    gen = MarkdownDataDictGen(schema, separate_erd_components=False)

    output = gen.serialize()

    # Should have single ERD diagram section
    assert "## ERD Diagram" in output, "Should have single ERD Diagram section"
    assert "## ERD Diagrams" not in output, "Should not have multiple ERD Diagrams section"
    assert "### Component" not in output, "Should not have component subsections"


def test_class_descendants_have_relationships(input_path):
    """Test the helper method for checking if descendants have relationships."""
    schema = str(input_path("connected_components_test.yaml"))
    gen = MarkdownDataDictGen(schema)

    # Get classes with relationships first
    connected_components, _, _ = gen._detect_erd_connected_components()
    classes_with_relationships = set()
    for component in connected_components:
        classes_with_relationships.update(component)

    # Test that Animal's descendants have relationships (Dog connects to PersonWithBase)
    assert gen._class_descendants_have_relationships("Animal", classes_with_relationships), (
        "Animal descendants should have relationships through Dog"
    )

    # Test that BaseEntity's descendants have relationships (ContactInfo is in a component)
    assert gen._class_descendants_have_relationships("BaseEntity", classes_with_relationships), (
        "BaseEntity descendants should have relationships through ContactInfo"
    )

    # Test a class with no descendants
    assert not gen._class_descendants_have_relationships("ConfigSettings", classes_with_relationships), (
        "ConfigSettings should have no descendants with relationships"
    )


def test_dog_in_connected_component(input_path):
    """Test that Dog is in a connected component with PersonWithBase."""
    schema = str(input_path("connected_components_test.yaml"))
    gen = MarkdownDataDictGen(schema)

    connected_components, _, _ = gen._detect_erd_connected_components()
    component_sets = [set(comp) for comp in connected_components]

    # Find which component contains Dog
    dog_component = None
    for comp_set in component_sets:
        if "Dog" in comp_set:
            dog_component = comp_set
            break

    assert dog_component is not None, "Dog should be in a connected component"
    # Dog should be with PersonWithBase (via owner slot) and ContactInfo (via PersonWithBase.contact)
    assert "PersonWithBase" in dog_component, (
        "Dog should be in same component as PersonWithBase (its relationship target)"
    )
    assert "ContactInfo" in dog_component, "ContactInfo should be in same component via PersonWithBase"


def test_basic_output_structure(input_path):
    """Test that generated output has expected basic structure."""
    schema = str(input_path("connected_components_test.yaml"))
    gen = MarkdownDataDictGen(schema)

    output = gen.serialize()

    # Should have main sections
    assert "# CONNECTED-COMPONENTS-TEST" in output, "Should have title"
    assert "## Class Diagram" in output, "Should have class diagram section"
    assert "## Classes" in output, "Should have classes section"
    assert "## Slots" in output, "Should have slots section"
    assert "## Enums" in output, "Should have enums section"

    # Check for mermaid diagram
    assert "```mermaid" in output, "Should have mermaid code blocks"
    assert "classDiagram" in output, "Should have class diagram"


def test_class_attributes_table(input_path):
    """Test that class attributes are rendered as tables."""
    schema = str(input_path("connected_components_test.yaml"))
    gen = MarkdownDataDictGen(schema)

    output = gen.serialize()

    # Person class should have attributes table with name, address, employment
    assert "| Name |" in output, "Should have Name column in attributes table"
    # Check for some expected attributes
    assert "address" in output.lower(), "Should mention address attribute"
    assert "employment" in output.lower(), "Should mention employment attribute"


def test_enum_values_table(input_path):
    """Test that enum values are rendered as tables."""
    schema = str(input_path("connected_components_test.yaml"))
    gen = MarkdownDataDictGen(schema)

    output = gen.serialize()

    # StatusEnum should have permissible values
    assert "StatusEnum" in output, "Should have StatusEnum section"
    assert "active" in output, "Should have 'active' enum value"
    assert "inactive" in output, "Should have 'inactive' enum value"


_ERD_CACHE_SCHEMA = dedent(
    """\
    id: https://example.org/erd-cache
    name: erd_cache
    prefixes:
      linkml: https://w3id.org/linkml/
    imports:
      - linkml:types
    default_range: string
    classes:
      Base:
        attributes:
          id:
            identifier: true
      Alpha:
        is_a: Base
        attributes:
          ref:
            range: Beta
      Beta:
        is_a: Base
        attributes:
          ref:
            range: Gamma
      Gamma:
        is_a: Base
        attributes:
          ref:
            range: Alpha
    """
)


def test_erdiagram_generator_is_cached_across_classes(tmp_path):
    """``MarkdownDataDictGen`` used to instantiate a fresh ``ERDiagramGenerator``
    (and therefore re-parse the entire schema YAML) once per class and once per
    connected ERD component. On non-trivial schemas this dominated runtime.

    Regression: serializing a schema with several classes must construct at
    most one ``ERDiagramGenerator`` per distinct configuration (full vs.
    per-class) for the whole ``serialize`` call.
    """
    schema_path = tmp_path / "schema.yaml"
    schema_path.write_text(_ERD_CACHE_SCHEMA)

    call_count = 0
    real_cls = mdd_module.ERDiagramGenerator

    def counting_factory(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        return real_cls(*args, **kwargs)

    with patch.object(mdd_module, "ERDiagramGenerator", side_effect=counting_factory) as patched:
        patched.__name__ = "ERDiagramGenerator"
        gen = MarkdownDataDictGen(str(schema_path))
        output = gen.serialize()

    # 3 non-abstract classes (Alpha, Beta, Gamma) plus per-component ERD;
    # without caching this would be roughly len(non-abstract classes) + len(components)
    # constructions. The cached implementation tops out at one full-config
    # instance and one per-class-config instance, regardless of schema size.
    assert call_count <= 2, (
        f"ERDiagramGenerator was instantiated {call_count} times; "
        "expected at most 2 (one full-ERD config, one per-class-ERD config)."
    )
    # Sanity: cached helpers expose the constructed generators
    assert hasattr(gen, "_full_erd_generator")
    assert hasattr(gen, "_per_class_erd_generator")
    # Sanity: the produced markdown still contains the expected ERD/class sections
    assert "## Class Diagram" in output
    assert "Alpha" in output and "Beta" in output and "Gamma" in output


def test_diagram_legend_is_optional_and_comes_first(input_path):
    """The legend appears only on request, before the class diagram."""
    schema = str(input_path("connected_components_test.yaml"))

    assert "## Diagram Legend" not in MarkdownDataDictGen(schema).serialize()

    output = MarkdownDataDictGen(schema, erd_legend=True).serialize()

    assert output.index("## Diagram Legend") < output.index("## Class Diagram")
    for meaning in ("Exactly one", "Zero or one", "One or more", "Zero or more"):
        assert meaning in output
    # A blank line after the table keeps the diagram out of the table.
    assert "| Optional, multivalued |\n\n" in output
    # Without a Kroki server the table describes each shape in words and the class legend stays a Mermaid block.
    for shape in ("two bars", "circle and bar", "crow's foot and bar", "crow's foot and circle"):
        assert shape in output
    assert "Child ..> Mixin" in output
    # The class diagram legend reads left to right.
    assert "classDiagram\n    direction LR" in output


def test_diagram_legend_table_shows_the_connector_pictures(input_path, tmp_path):
    """With a Kroki server, each table row shows the picture of its connector."""
    schema = str(input_path("connected_components_test.yaml"))
    mock_response = MagicMock()
    mock_response.read.return_value = b"<svg>mocked</svg>"
    mock_response.__enter__ = MagicMock(return_value=mock_response)
    mock_response.__exit__ = MagicMock(return_value=False)

    with patch("urllib.request.urlopen", return_value=mock_response):
        output = MarkdownDataDictGen(
            schema, erd_legend=True, kroki_server="https://kroki.example", diagram_dir=str(tmp_path)
        ).serialize()

    for shape, name in (
        ("two bars", "exactly_one"),
        ("circle and bar", "zero_or_one"),
        ("crow's foot and bar", "one_or_more"),
        ("crow's foot and circle", "zero_or_more"),
    ):
        assert f"![{shape}]({tmp_path.name}/erd_legend_{name}.svg)" in output


_URI_SCHEMA = """
id: https://example.org/uris
name: uris
prefixes:
  ex: https://example.org/uris/
  prov: http://www.w3.org/ns/prov#
  linkml: https://w3id.org/linkml/
default_prefix: ex
imports:
  - linkml:types
classes:
  Run:
    class_uri: prov:Activity
    broad_mappings:
      - prov:Entity
    slots:
      - started
slots:
  started:
    range: string
    slot_uri: prov:startedAtTime
    related_mappings:
      - prov:generatedAtTime
"""


@pytest.fixture
def uri_schema(tmp_path):
    path = tmp_path / "uris.yaml"
    path.write_text(_URI_SCHEMA)
    return str(path)


def test_uris_are_hidden_by_default(uri_schema):
    output = MarkdownDataDictGen(uri_schema).serialize()
    assert "URI:" not in output
    assert "mappings:" not in output


def test_uris_option_shows_class_and_slot_uris_with_mappings(uri_schema):
    output = MarkdownDataDictGen(uri_schema, uris=True).serialize()
    assert "URI: [prov:Activity](http://www.w3.org/ns/prov#Activity)" in output
    assert "Broad mappings: [prov:Entity](http://www.w3.org/ns/prov#Entity)" in output
    assert "<br/>URI: [prov:startedAtTime](http://www.w3.org/ns/prov#startedAtTime)" in output
    assert "<br/>Related mappings: [prov:generatedAtTime](http://www.w3.org/ns/prov#generatedAtTime)" in output
    assert "Mappings: [prov:startedAtTime]" not in output


_HIERARCHY_SCHEMA = """
id: https://example.org/hierarchy
name: hierarchy
prefixes:
  ex: https://example.org/hierarchy/
  linkml: https://w3id.org/linkml/
default_prefix: ex
imports:
  - linkml:types
classes:
  Base:
    description: A root class with a child
  Middle:
    is_a: Base
    description: A class with a parent and a child
  Leaf:
    is_a: Middle
    description: A class with a parent
  Tagged:
    mixin: true
    description: A mixin
  Marked:
    mixins:
      - Tagged
    description: A class that only uses a mixin
  Lone:
    description: A class with no parent, no child and no relationship
"""


def test_standalone_section_lists_only_classes_outside_the_hierarchy(tmp_path):
    path = tmp_path / "hierarchy.yaml"
    path.write_text(_HIERARCHY_SCHEMA)

    output = MarkdownDataDictGen(str(path)).serialize()

    standalone = output.split("## Standalone Classes")[1].split("\n## ")[0]
    assert "[Lone](#lone)" in standalone
    for name in ("Base", "Middle", "Leaf", "Marked"):
        assert f"[{name}](" not in standalone, name


_NARROWING_SCHEMA = """
id: https://example.org/narrowing
name: narrowing
prefixes:
  ex: https://example.org/narrowing/
  linkml: https://w3id.org/linkml/
default_prefix: ex
imports:
  - linkml:types
classes:
  Thing:
    slots:
      - label
      - part
  Named:
    is_a: Thing
    slot_usage:
      label:
        required: true
      part:
        range: Named
  Plain:
    is_a: Thing
  Nicknamed:
    is_a: Named
slots:
  label:
    range: string
  part:
    range: Thing
"""


def _class_section(output: str, name: str) -> str:
    return output.split(f"### {name}\n")[1].split("\n### ")[0]


def test_slot_usage_keeps_a_slot_under_the_class_it_is_inherited_from(tmp_path):
    path = tmp_path / "narrowing.yaml"
    path.write_text(_NARROWING_SCHEMA)

    output = MarkdownDataDictGen(str(path)).serialize()

    named = _class_section(output, "Named")
    inherited = named.split("Inherited from:")[1]
    assert "label" in inherited
    assert "*(narrowed as required)*" in inherited
    assert "*(narrowed to Named)*" in inherited
    assert "narrowed" not in _class_section(output, "Plain")


def test_slot_narrowed_by_a_parent_stays_under_the_class_that_declares_it(tmp_path):
    path = tmp_path / "narrowing.yaml"
    path.write_text(_NARROWING_SCHEMA)

    output = MarkdownDataDictGen(str(path)).serialize()

    nicknamed = _class_section(output, "Nicknamed")
    assert "Inherited from:&nbsp;[Named]" not in nicknamed
    inherited = nicknamed.split("Inherited from:&nbsp;[Thing]")[1]
    assert "*(narrowed as required by [Named](#named))*" in inherited
    assert "*(narrowed to Named by [Named](#named))*" in inherited


def test_narrowing_names_the_class_that_did_it_when_a_child_only_refines(tmp_path):
    schema = _NARROWING_SCHEMA.replace(
        "  Nicknamed:\n    is_a: Named\n",
        "  Nicknamed:\n    is_a: Named\n    slot_usage:\n      label:\n        description: A nickname\n",
    )
    path = tmp_path / "narrowing.yaml"
    path.write_text(schema)

    output = MarkdownDataDictGen(str(path)).serialize()

    assert "*(narrowed as required by [Named](#named))*" in _class_section(output, "Nicknamed")


def test_parents_lists_the_whole_chain_nearest_first(tmp_path):
    path = tmp_path / "narrowing.yaml"
    path.write_text(_NARROWING_SCHEMA)

    parents = _class_section(MarkdownDataDictGen(str(path)).serialize(), "Nicknamed").split("#### Parents")[1]

    assert parents.index("[Named](#named)") < parents.index("[Thing](#thing)")
    assert "\n     * [Thing](#thing)" in parents


def test_referenced_by_lists_each_reference_once(tmp_path):
    path = tmp_path / "narrowing.yaml"
    path.write_text(_NARROWING_SCHEMA)

    output = MarkdownDataDictGen(str(path)).serialize()

    referenced = _class_section(output, "Named").split("#### Referenced by:")[1]
    lines = [line for line in referenced.splitlines() if "**[" in line]
    assert len(lines) == len(set(lines))


_REFERENCE_SCHEMA = """
id: https://example.org/reference
name: reference
prefixes:
  ex: https://example.org/reference/
  linkml: https://w3id.org/linkml/
default_prefix: ex
imports:
  - linkml:types
classes:
  Thing:
    description: Anything at all
    slots:
      - isPartOf
  Item:
    is_a: Thing
    slots:
      - isPartOf
    slot_usage:
      isPartOf:
        range: Item
  Box:
    is_a: Thing
    slots:
      - isPartOf
  Entity:
    mixin: true
  Tagged:
    mixin: true
  Agent:
    is_a: Thing
    description: Something that acts
    mixins:
      - Entity
      - Tagged
  SoftwareAgent:
    is_a: Agent
    mixins:
      - Entity
  Bot:
    is_a: SoftwareAgent
    mixins:
      - Tagged
slots:
  isPartOf:
    range: Thing
"""


@pytest.fixture
def reference_output(tmp_path) -> str:
    """Return the data dictionary of a schema with a narrowed range and ancestors that use mixins."""
    path = tmp_path / "reference.yaml"
    path.write_text(_REFERENCE_SCHEMA)
    return MarkdownDataDictGen(str(path)).serialize()


def _referenced_by(output: str, name: str) -> str:
    """Return the "Referenced by:" list of a class section."""
    return _class_section(output, name).split("#### Referenced by:")[1].split("\n#")[0]


@pytest.mark.parametrize(
    ("target", "referrer", "listed"),
    [
        ("Thing", "Item", False),
        ("Item", "Item", True),
        ("Thing", "Box", True),
        ("Thing", "Thing", True),
        ("Item", "Box", False),
    ],
)
def test_referenced_by_follows_the_range_induced_on_the_referring_class(
    reference_output: str, target: str, referrer: str, listed: bool
) -> None:
    """A slot is listed under the class that it points at on the referring class, narrowed or not."""
    line = f" *  **[{referrer}](#{referrer.lower()})** : isPartOf  <sub>0..1</sub> "

    assert (line in _referenced_by(reference_output, target).splitlines()) is listed


def test_referenced_by_is_absent_when_every_referrer_narrows_the_range_away(tmp_path) -> None:
    """A class that no induced slot points at has no "Referenced by:" section."""
    schema = _REFERENCE_SCHEMA.replace(
        "  Thing:\n", "  Thing:\n    abstract: true\n    slot_usage:\n      isPartOf:\n        range: Box\n"
    )
    path = tmp_path / "reference.yaml"
    path.write_text(schema)

    output = MarkdownDataDictGen(str(path)).serialize()

    assert "#### Referenced by:" not in _class_section(output, "Thing")
    assert "**[Thing](#thing)** : isPartOf" in _referenced_by(output, "Box")


def _parents(output: str, name: str) -> str:
    """Return the "Parents" list of a class section."""
    return _class_section(output, name).split("#### Parents")[1].split("\n#")[0].strip("\n")


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        (
            "Bot",
            " * [SoftwareAgent](#softwareagent) (also [Entity](#entity))\n"
            "     * [Agent](#agent) (also [Entity](#entity), [Tagged](#tagged)) - Something that acts\n"
            "         * [Thing](#thing) - Anything at all",
        ),
        (
            "SoftwareAgent",
            " * [Agent](#agent) (also [Entity](#entity), [Tagged](#tagged)) - Something that acts\n"
            "     * [Thing](#thing) - Anything at all",
        ),
        ("Item", " * [Thing](#thing) - Anything at all"),
    ],
)
def test_parents_names_the_mixins_of_each_ancestor_beside_it(reference_output: str, name: str, expected: str) -> None:
    """Each ancestor carries its own mixins; the mixins of the class itself stay in the "Uses" section."""
    assert _parents(reference_output, name) == expected


def test_parents_chain_without_mixins_is_unchanged(tmp_path) -> None:
    """A chain whose ancestors use no mixin is written as a plain link per level."""
    path = tmp_path / "narrowing.yaml"
    path.write_text(_NARROWING_SCHEMA)

    parents = _parents(MarkdownDataDictGen(str(path)).serialize(), "Nicknamed")

    assert parents == " * [Named](#named)\n     * [Thing](#thing)"


_DIAGRAM_OPTIONS_SCHEMA = """
id: https://example.org/diagram-options
name: diagram_options
prefixes:
  linkml: https://w3id.org/linkml/
  ex: https://example.org/
default_prefix: ex
imports:
  - linkml:types
default_range: string
classes:
  Base:
    attributes:
      id:
        identifier: true
  Child:
    is_a: Base
  Other:
    attributes:
      id:
        identifier: true
  Linked:
    attributes:
      ref:
        range: Other
"""


@pytest.fixture
def diagram_options_schema(tmp_path):
    path = tmp_path / "diagram_options.yaml"
    path.write_text(_DIAGRAM_OPTIONS_SCHEMA)
    return str(path)


def test_diagram_theme_vars_absent_by_default(diagram_options_schema):
    """Without the option, no diagram carries an %%{init}%% directive."""
    output = MarkdownDataDictGen(diagram_options_schema).serialize()

    assert "%%{init" not in output
    assert "## Class Diagram" in output
    assert "## ERD Diagram" in output


def test_diagram_theme_vars_from_json_file(tmp_path, diagram_options_schema):
    """A JSON theme-vars file is loaded and its init directive appears on every diagram."""
    theme_path = tmp_path / "theme.json"
    theme_path.write_text(json.dumps({"primaryColor": "#336699"}))

    output = MarkdownDataDictGen(diagram_options_schema, diagram_theme_vars=str(theme_path)).serialize()

    expected_directive = '%%{init: {"theme": "base", "themeVariables": {"primaryColor": "#336699"}}}%%'
    assert output.count(expected_directive) >= 2  # the overview class diagram and the ERD diagram
    # The directive sits inside the mermaid code fence it decorates.
    class_diagram_block = output.split("## Class Diagram", 1)[1].split("```mermaid\n", 1)[1]
    assert class_diagram_block.startswith(expected_directive)
    erd_block = output.split("## ERD Diagram", 1)[1].split("```mermaid\n", 1)[1]
    assert erd_block.startswith(expected_directive)
    # Child has no ERD references, so it gets a local class diagram; it must carry the directive too.
    child_section = _class_section(output, "Child")
    assert expected_directive in child_section
    # Linked has an ERD reference, so its per-class diagram is an ERD fragment; it must carry it too.
    linked_section = _class_section(output, "Linked")
    assert expected_directive in linked_section


def test_diagram_theme_vars_from_yaml_file(tmp_path, diagram_options_schema):
    """A YAML theme-vars file is loaded the same way as JSON."""
    theme_path = tmp_path / "theme.yaml"
    theme_path.write_text(yaml.safe_dump({"primaryColor": "#336699"}))

    output = MarkdownDataDictGen(diagram_options_schema, diagram_theme_vars=str(theme_path)).serialize()

    expected_directive = '%%{init: {"theme": "base", "themeVariables": {"primaryColor": "#336699"}}}%%'
    assert expected_directive in output


def test_diagram_focus_style_default_is_unchanged(diagram_options_schema):
    """Without the option, the focused-class style line is the module's unchanged default."""
    output = MarkdownDataDictGen(diagram_options_schema).serialize()

    assert f"style Child {_FOCUS_STYLE}" in output
    assert f"style Linked {_FOCUS_STYLE}" in output


def test_diagram_focus_style_custom_value_replaces_default(diagram_options_schema):
    """A custom --diagram-focus-style value replaces the default on every focused diagram."""
    custom_style = "fill:#00ff00,stroke:#000000,stroke-width:1px"

    output = MarkdownDataDictGen(diagram_options_schema, diagram_focus_style=custom_style).serialize()

    assert f"style Child {custom_style}" in output
    assert f"style Linked {custom_style}" in output
    assert _FOCUS_STYLE not in output


@pytest.fixture
def two_source_schema(tmp_path):
    """A schema that imports a second schema; each defines one class and the second an enum."""
    (tmp_path / "part.yaml").write_text(
        dedent(
            """
            id: https://example.org/part
            name: part
            title: Demo part
            description: The imported part.
            prefixes:
              linkml: https://w3id.org/linkml/
            imports:
              - linkml:types
            default_range: string
            classes:
              Part:
                attributes:
                  id:
                    identifier: true
            enums:
              PartKind:
                permissible_values:
                  a:
            """
        )
    )
    main = tmp_path / "main.yaml"
    main.write_text(
        dedent(
            """
            id: https://example.org/main
            name: main
            title: Demo
            prefixes:
              linkml: https://w3id.org/linkml/
            imports:
              - linkml:types
              - part
            default_range: string
            classes:
              Whole:
                is_a: Part
            """
        )
    )
    return str(main)


def test_group_by_source_off_by_default(two_source_schema):
    output = MarkdownDataDictGen(two_source_schema, anchor_style="mkdocs").serialize()
    assert "\n## Part\n" not in output
    assert "## Enums" in output


def test_group_by_source_sections_follow_import_order(two_source_schema):
    output = MarkdownDataDictGen(two_source_schema, anchor_style="mkdocs", group_by_source=True).serialize()
    assert output.index("\n## Part\n") < output.index("\n## Demo\n")
    part = output[output.index("\n## Part\n") : output.index("\n## Demo\n")]
    main = output[output.index("\n## Demo\n") : output.index("\n## Slots\n")]
    assert "Demo part" not in output
    assert "The imported part." in part
    assert "### Part" in part and "### PartKind" in part
    assert "### Whole" in main and "### Part\n" not in main
    assert "## Enums" not in output


def test_source_order_lists_named_sections_first(two_source_schema):
    output = MarkdownDataDictGen(
        two_source_schema, anchor_style="mkdocs", group_by_source=True, source_order="main,part"
    ).serialize()
    assert output.index("\n## Demo\n") < output.index("\n## Part\n")


def test_source_order_rejects_unknown_schema(two_source_schema):
    gen = MarkdownDataDictGen(two_source_schema, anchor_style="mkdocs", group_by_source=True, source_order="nope")
    with pytest.raises(ValueError, match="nope"):
        gen.serialize()


def test_group_by_source_lists_sources_and_indexes_each_section(two_source_schema):
    output = MarkdownDataDictGen(two_source_schema, anchor_style="mkdocs", group_by_source=True).serialize()
    sources = output[output.index("\n## Sources\n") : output.index("\n## Part\n")]
    assert "[Part](#part)" in sources and "[Demo](#demo)" in sources
    part = output[output.index("\n## Part\n") : output.index("\n## Demo\n")]
    assert "| Kind |" in part
    assert "Class |" in part and "Enum |" in part


def test_group_by_source_groups_slots_by_defining_schema(two_source_schema):
    output = MarkdownDataDictGen(two_source_schema, anchor_style="mkdocs", group_by_source=True).serialize()
    slots = output[output.index("\n## Slots\n") :]
    assert "\n### Part\n" in slots


def _annotated(two_source_schema, tmp_path, section, title="Demo part"):
    """Rewrite the fixture so that class Whole carries a section annotation."""
    main = tmp_path / "main.yaml"
    main.write_text(main.read_text().replace("is_a: Part", f"is_a: Part\n    annotations:\n      section: {section}"))
    part = tmp_path / "part.yaml"
    part.write_text(part.read_text().replace("Demo part", title))
    return str(main)


def test_section_annotation_moves_a_class_to_the_named_section(two_source_schema, tmp_path):
    path = _annotated(two_source_schema, tmp_path, "part")
    output = MarkdownDataDictGen(path, anchor_style="mkdocs", group_by_source=True).serialize()
    # Demo holds nothing now, so its section is omitted; Whole renders under Part
    assert "\n## Demo\n" not in output
    part = output[output.index("\n## Part\n") : output.index("\n## Slots\n")]
    assert "### Whole" in part and "### Part\n" in part


def test_section_annotation_names_an_unknown_section(two_source_schema, tmp_path):
    path = _annotated(two_source_schema, tmp_path, "nope")
    gen = MarkdownDataDictGen(path, anchor_style="mkdocs", group_by_source=True)
    with pytest.raises(ValueError, match="nope"):
        gen.serialize()


def test_heading_keeps_the_title_as_written(two_source_schema, tmp_path):
    path = _annotated(two_source_schema, tmp_path, "part", title="iCalendar")
    output = MarkdownDataDictGen(path, anchor_style="mkdocs", group_by_source=True).serialize()
    assert "\n## iCalendar\n" in output


def test_dark_theme_vars_add_a_second_image_for_each_diagram(tmp_path):
    renderer = DiagramRenderer(
        kroki_server="http://kroki.test", diagram_dir=str(tmp_path / "images"), dark_theme_vars={"lineColor": "#fff"}
    )
    response = MagicMock()
    response.read.return_value = b"<svg/>"
    response.__enter__ = MagicMock(return_value=response)
    response.__exit__ = MagicMock(return_value=False)
    with patch("urllib.request.urlopen", return_value=response):
        out = renderer.render("classDiagram\nA --> B", diagram_name="d")
    assert out == "![d](images/d.svg#only-light)![d_dark](images/d_dark.svg#only-dark)"
    assert (tmp_path / "images" / "d_dark.svg").exists()


def test_dark_theme_vars_leave_inline_diagrams_single():
    out = DiagramRenderer(dark_theme_vars={"lineColor": "#fff"}).render("classDiagram\nA --> B")
    assert out.count("```mermaid") == 1


def test_erd_per_section_draws_only_sections_that_have_a_link(two_source_schema, tmp_path):
    main = tmp_path / "main.yaml"
    main.write_text(main.read_text().replace("is_a: Part", "attributes:\n      owns:\n        range: Part"))
    options = {"anchor_style": "mkdocs", "group_by_source": True}
    plain = MarkdownDataDictGen(str(main), **options).serialize()
    drawn = MarkdownDataDictGen(str(main), erd_per_section=True, **options).serialize()
    assert drawn.count("erDiagram") == plain.count("erDiagram") + 1
    section = drawn[drawn.index("\n## main\n") if "\n## main\n" in drawn else drawn.index("\n## Demo\n") :]
    assert "erDiagram" in section[: section.index("### Whole")]


def test_erd_draws_classes_when_the_tree_root_is_abstract(tmp_path):
    path = tmp_path / "root.yaml"
    path.write_text(
        dedent("""\
    id: https://example.org/root
    name: root
    prefixes: {linkml: 'https://w3id.org/linkml/', ex: 'https://example.org/'}
    default_prefix: ex
    default_range: string
    imports: [linkml:types]
    slots:
      id: {identifier: true}
    classes:
      Thing:
        tree_root: true
        abstract: true
        slots: [id]
      Box:
        is_a: Thing
    """)
    )
    out = MarkdownDataDictGen(str(path), separate_erd_components=False).serialize()
    erd = out.split("## ERD Diagram")[1].split("```")[1]
    assert "Box {" in erd


def test_section_annotation_of_a_narrowed_slot_is_read(tmp_path):
    path = tmp_path / "root.yaml"
    path.write_text(
        dedent("""\
    id: https://example.org/root
    name: root
    prefixes: {linkml: 'https://w3id.org/linkml/', ex: 'https://example.org/'}
    default_prefix: ex
    default_range: string
    imports: [linkml:types]
    slots:
      note:
        annotations: {section: nope}
    classes:
      Box:
        slots: [note]
        slot_usage:
          note: {required: true}
    """)
    )
    with pytest.raises(ValueError, match="Unknown section 'nope' on Box_note"):
        MarkdownDataDictGen(str(path), group_by_source=True).serialize()
