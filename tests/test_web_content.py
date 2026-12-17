"""The web frontend's generated lists and translations must match app.py and clinicguard/i18n.py."""
from tools import export_web_content


def test_generated_content_is_up_to_date():
    committed = export_web_content.OUT.read_text(encoding="utf-8").replace("\r\n", "\n")  # git may convert on Windows
    assert committed == export_web_content.render(), "run: python tools/export_web_content.py"
