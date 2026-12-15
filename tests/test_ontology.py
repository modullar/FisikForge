import xml.etree.ElementTree as ET
from pathlib import Path

OWL = "{http://www.w3.org/2002/07/owl#}"
FILE = Path(__file__).resolve().parent.parent / "ontology" / "design_memory.owl"


def test_classes_and_properties_have_domain_and_range():
    root = ET.parse(FILE).getroot()
    assert len(root.findall(f"{OWL}Class")) == 9
    props = root.findall(f"{OWL}ObjectProperty")
    assert len(props) == 8 and all(len(p) == 2 for p in props)
