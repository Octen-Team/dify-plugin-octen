"""The YAML definitions agree with the code and with each other."""
import pathlib
import re

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOL_FILES = sorted((ROOT / "tools").glob("*.yaml"))
CJK = re.compile(r"[\u4e00-\u9fff]")


def test_provider_lists_every_tool_yaml():
    provider = yaml.safe_load((ROOT / "provider/octen.yaml").read_text())
    assert sorted(provider["tools"]) == sorted(f"tools/{p.name}" for p in TOOL_FILES)


def test_each_tool_definition_is_consistent():
    assert TOOL_FILES
    for path in TOOL_FILES:
        doc = yaml.safe_load(path.read_text())
        assert doc["identity"]["name"] == path.stem
        assert (ROOT / doc["extra"]["python"]["source"]).exists()
        for param in doc["parameters"]:
            assert param["label"]["en_US"] and param["human_description"]["en_US"], (path.name, param["name"])
            assert param["form"] in ("llm", "form")
            if param["form"] == "llm":
                assert param.get("llm_description"), (path.name, param["name"])
            if param["type"] == "select":
                values = [o["value"] for o in param["options"]]
                assert param.get("default") in values, (path.name, param["name"])
            if param["type"] == "number" and "default" in param:
                assert param["min"] <= param["default"] <= param["max"], (path.name, param["name"])


def test_no_chinese_in_shipped_text():
    for path in [*TOOL_FILES, ROOT / "provider/octen.yaml", ROOT / "manifest.yaml"]:
        assert not CJK.search(path.read_text()), path.name


def test_manifest_points_to_this_plugin():
    manifest = yaml.safe_load((ROOT / "manifest.yaml").read_text())
    assert manifest["author"] == "octen" and manifest["name"] == "octen"
    assert manifest["plugins"]["tools"] == ["provider/octen.yaml"]
    assert manifest["network"]["domains"] == ["api.octen.ai"]
    assert manifest["privacy"] == "PRIVACY.md"


def test_each_tool_declares_the_result_output():
    for path in TOOL_FILES:
        if path.stem == "octen_search":
            continue  # the 0.0.x tool keeps its JSON output for existing workflows
        schema = yaml.safe_load(path.read_text()).get("output_schema") or {}
        assert schema.get("properties", {}).get("result", {}).get("type") == "object", path.name


def test_agents_can_pass_place_coordinates():
    params = {p["name"]: p for p in yaml.safe_load((ROOT / "tools/place_search.yaml").read_text())["parameters"]}
    for name in ("latitude", "longitude", "radius"):
        assert params[name]["form"] == "llm", name


def test_credential_keeps_the_marketplace_field_name():
    # Marketplace octen/octen 0.0.2 saved the key as octen_api_key; renaming it drops users' keys on upgrade.
    provider = yaml.safe_load((ROOT / "provider/octen.yaml").read_text())
    assert list(provider["credentials_for_provider"]) == ["octen_api_key"]


LOCATION_WORDING = {
    "city": "The user's approximate location: free text city name.",
    "region": "The user's approximate location: free text region, such as a state or province.",
    "country": "The user's approximate location: a two-letter ISO 3166-1 alpha-2 country code, or a country name.",
    "timezone": "The user's approximate location: an IANA time zone.",
}


def test_web_and_image_tools_let_agents_pass_a_location():
    for stem in ("web_search", "web_search_premier", "broad_search", "image_search"):
        params = {p["name"]: p for p in yaml.safe_load((ROOT / f"tools/{stem}.yaml").read_text())["parameters"]}
        for name, text in LOCATION_WORDING.items():
            param = params[name]
            assert param["form"] == "llm" and param["type"] == "string" and not param["required"], (stem, name)
            assert param["human_description"]["en_US"] == text, (stem, name)
            assert param["llm_description"] == text, (stem, name)


def test_image_count_allows_30():
    count = {p["name"]: p for p in yaml.safe_load((ROOT / "tools/image_search.yaml").read_text())["parameters"]}["count"]
    assert (count["max"], count["human_description"]["en_US"]) == (30, "Number of images to return, from 1 to 30.")
