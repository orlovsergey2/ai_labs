import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from lab10_demo import dispatch

def test_forbidden_tool():
    res = dispatch("delete_database", "{}")
    assert res == {"error": "forbidden_tool"}

def test_invalid_ip():
    res = dispatch("lookup_ip", '{"ip": "это-не-IP"}')
    assert res["error"] == "invalid_arguments"
    assert "IP" in res["details"] or "bytes" in res["details"] or "does not appear" in res["details"]

def test_extra_field():
    res = dispatch("get_incident", '{"incident_id": "INC-101", "admin": true}')
    assert res["error"] == "invalid_arguments"

def test_not_found():
    res = dispatch("get_incident", '{"incident_id": "INC-999"}')
    assert res == {"data": {"error": "not_found"}}

def test_valid_incident():
    res = dispatch("get_incident", '{"incident_id": "INC-101"}')
    assert res["data"]["severity"] == "high"

def test_valid_ip():
    res = dispatch("lookup_ip", '{"ip": "203.0.113.42"}')
    assert res["data"]["risk"] == "high"

if __name__ == "__main__":
    test_forbidden_tool()
    test_invalid_ip()
    test_extra_field()
    test_not_found()
    test_valid_incident()
    test_valid_ip()
    print("Все тесты пройдены успешно!")