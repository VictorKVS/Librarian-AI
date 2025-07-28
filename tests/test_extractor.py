
import pytest
from core.tools.extractor import extract_entities

@pytest.fixture
def example_text():
    return "Доктор Иванов из клиники МЕДСАН обследовал пациента 12 мая 2023 года в Санкт-Петербурге."

def test_entity_extraction_structure(example_text):
    entities = extract_entities(example_text)
    assert isinstance(entities, list)
    for entity in entities:
        assert "text" in entity
        assert "type" in entity
        assert isinstance(entity["text"], str)
        assert isinstance(entity["type"], str)

def test_entity_types(example_text):
    entities = extract_entities(example_text)
    expected_types = {"PERSON", "ORG", "DATE", "GPE"}
    extracted_types = set(e["type"] for e in entities)
    assert expected_types.issubset(extracted_types)

def test_entity_positions(example_text):
    entities = extract_entities(example_text)
    for entity in entities:
        assert "start" in entity and "end" in entity
        assert isinstance(entity["start"], int)
        assert isinstance(entity["end"], int)
        assert entity["start"] < entity["end"]
        assert example_text[entity["start"]:entity["end"]] == entity["text"]

def test_empty_input():
    assert extract_entities("") == []

@pytest.mark.parametrize("text", [
    "Просто шум без смысла",
    "12345 ???",
    "    ",
])
def test_noise_and_empty_cases(text):
    entities = extract_entities(text)
    assert isinstance(entities, list)
    assert all("text" in e and "type" in e for e in entities)
