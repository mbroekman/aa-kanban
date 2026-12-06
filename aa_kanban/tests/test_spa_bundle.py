"""The SPA template must point at bundle files that ship in the package."""

# Standard Library
import re
from pathlib import Path

# Django
from django.test import SimpleTestCase

APP_DIR = Path(__file__).resolve().parent.parent


class SpaBundlePathsTest(SimpleTestCase):
    def test_static_paths_in_spa_template_exist(self):
        template = (APP_DIR / "templates" / "aa_kanban" / "spa.html").read_text(
            encoding="utf-8"
        )
        paths = re.findall(r"{% static '(aa_kanban/spa/[^']+)' %}", template)
        self.assertTrue(paths, "spa.html references no SPA bundle files")
        for path in paths:
            self.assertTrue(
                (APP_DIR / "static" / path).is_file(),
                f"spa.html references {path}, which is not in the package",
            )

    def test_no_nested_assets_folder(self):
        nested = APP_DIR / "static" / "aa_kanban" / "spa" / "assets" / "assets"
        self.assertFalse(nested.exists(), f"Nested build output found: {nested}")
