import a2ui_agent_kit
from a2ui_agent_kit import versions


def test_the_kit_speaks_v1_0_alone():
    assert versions.A2UI_VERSION == "1.0"


def test_package_imports():
    assert a2ui_agent_kit.__doc__
