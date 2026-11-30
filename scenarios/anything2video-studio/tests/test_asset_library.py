import hashlib
import io
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/film-production/scripts"))
import asset_library as library


class AssetLibraryTests(unittest.TestCase):
    def test_model_dependencies_survive_offline_replay(self):
        files = {"scene.gltf": b'{"asset":{"version":"2.0"}}', "textures/wood.png": b"wood"}

        def spec(name):
            data = files[name]
            return {"url": "https://example.org/" + name, "size": len(data),
                    "md5": hashlib.md5(data).hexdigest()}

        model = dict(spec("scene.gltf"), include={"textures/wood.png": spec("textures/wood.png")})
        with TemporaryDirectory() as temp, patch.dict(os.environ, A2V_ASSET_CACHE=temp + "/cache"):
            project = Path(temp) / "project"
            with patch.object(library, "api", return_value={"gltf": {"1k": {"gltf": model}}}), \
                    patch.object(library, "remote", side_effect=lambda url: io.BytesIO(files[url.split(".org/")[1]])):
                receipt = library.fetch(project, "model:wood", "1k")
            with patch.object(library, "api", side_effect=AssertionError("offline")):
                self.assertEqual(receipt, library.fetch(project, "model:wood", "1k"))
                texture = next(f for f in receipt["files"] if f["path"].endswith("/textures/wood.png"))
                (project / texture["path"]).write_bytes(b"edited")
                with self.assertRaisesRegex(ValueError, "修改"):
                    library.fetch(project, "model:wood", "1k")

    def test_pinned_free_pack_rejects_corrupt_download(self):
        with TemporaryDirectory() as temp, patch.dict(os.environ, A2V_ASSET_CACHE=temp + "/cache"):
            project = Path(temp) / "project"
            with patch.object(library, "remote", return_value=io.BytesIO(b"wrong")):
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    library.fetch(project, "animation:Dance_Loop", "standard")
            self.assertFalse(list(project.rglob("receipt.json")))
            with self.assertRaisesRegex(ValueError, "Standard"):
                library.fetch(project, "animation:Dance_Loop", "pro")
