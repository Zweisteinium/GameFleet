from gamefleet_backend.services.file_check import check, first_error, kind_of


def test_kind_of():
    assert kind_of("/data/server.properties") == "properties"
    assert kind_of("/data/ops.json") == "json"
    assert kind_of("/opt/x/docker-compose.yml") == "yaml"
    assert kind_of("/home/steam/Saved/Config/LinuxServer/Engine.ini") == "ini"
    assert kind_of("/etc/crontab") == "text"


def test_json_error_has_line_and_column():
    [problem] = check("json", '[\n  {"name": "a",}\n]')
    assert (problem.line, problem.severity) == (2, "error")
    assert problem.column == 15  # the trailing comma
    assert check("json", '[{"name": "a"}]') == []


def test_yaml_tab_and_indentation():
    [tab] = check("yaml", "services:\n  mc:\n\timage: x\n")
    assert tab.line == 3 and "spaces" in tab.message
    [indent] = check("yaml", "services:\n  mc:\n    environment:\n      A: 1\n     B: 2\n")
    assert indent.line == 5 and "indentation" in indent.message


def test_yaml_duplicate_key_like_compose():
    [problem] = check("yaml", "services:\n  mc:\n    image: a\n    image: b\n")
    assert problem.line == 4 and "image is set twice" in problem.message


def test_yaml_unclosed_quote_names_the_opening_line():
    [problem] = check("yaml", "a: 'x\nb: 2\n")
    assert "line 1" in problem.message


def test_compose_must_keep_the_service():
    assert check("yaml", "services:\n  mc:\n    image: x\n", service="mc") == []
    [problem] = check("yaml", "services:\n  other:\n    image: x\n", service="mc")
    assert problem.line == 1 and "mc" in problem.message


def test_properties_warnings_only():
    text = "#comment\nmotd=Hi\nwhite-list=true\npvp\nkey value\nmotd=Again\nmulti=a\\\n  b=c\n"
    problems = check("properties", text)
    assert [(p.line, p.severity) for p in problems] == [(4, "warning"), (6, "warning")]
    assert "line 2" in problems[1].message
    assert first_error(problems) is None


def test_ini_warnings():
    text = "orphan=1\n[/Script/Engine]\n+Paths=a\nbroken line\n[Unclosed\n; comment\n"
    lines = [(p.line, p.severity) for p in check("ini", text)]
    assert lines == [(1, "warning"), (4, "warning"), (5, "warning")]


def test_first_error_for_refused_save():
    assert first_error(check("json", "{")).startswith("Line 1, column 2:")
