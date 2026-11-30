"""验证豆包客户端的字幕、音频行程与恢复状态。"""
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import _bootstrap
import doubao_voice as voice
import studio_runtime
from production_gate import action_response


class VoiceTests(unittest.TestCase):
    def test_stream_uses_explicit_end_and_real_word_offsets(self):
        events = [
            {"code": 0, "data": "aGk="},
            {"code": 0, "sentence": {"text": "你好。", "words": [
                {"word": "你好。", "startTime": .2, "endTime": .8}]}},
            {"code": 0, "sentence": {"text": "你好。", "words": []}},
            {"code": voice.END_CODE, "usage": {"text_words": 3}},
        ]

        def response(items):
            r = BytesIO("\n".join(map(json.dumps, items)).encode())
            r.headers = {"X-Tt-Logid": "test"}
            return r

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "a.mp3"
            with patch.object(voice, "request", return_value=response(events)):
                provider = voice.stream_speech({}, "seed-tts-2.0", {}, path)
            self.assertEqual(path.read_bytes(), b"hi")
            cues, words = voice.timed_cues(provider["sentences"], 1)
            self.assertEqual(cues, [{"start_seconds": .2, "end_seconds": .8, "text": "你好。"}])
            self.assertEqual(words[0]["word"], "你好。")
            with patch.object(voice, "request", return_value=response(events[:-1])):
                with self.assertRaisesRegex(RuntimeError, "未正常结束"):
                    voice.stream_speech({}, "seed-tts-2.0", {}, path)

    def test_tts_roles_and_subtitle_options(self):
        p, resource = voice.speech_request({"text": "你好", "language": "zh-cn",
                                             "context_texts": ["自然"]})
        self.assertEqual(resource, "seed-tts-2.0")
        self.assertEqual(json.loads(p["req_params"]["additions"])["context_texts"], ["自然"])
        self.assertNotIn("model", p["req_params"])
        with self.assertRaisesRegex(ValueError, "原生字级字幕"):
            voice.speech_request({"text": "Bonjour", "language": "fr"})
        with self.assertRaisesRegex(ValueError, "不支持 context_texts"):
            voice.speech_request({"text": "你好", "resource_id": "seed-icl-2.0",
                                  "speaker": "S_example", "context_texts": ["自然"]})

    def test_audio_generated_cues_are_milliseconds(self):
        cues, _ = voice.timed_cues([{"text": "你好", "start_time": 300, "end_time": 1100}], 2, millis=True)
        self.assertEqual(cues[0]["end_seconds"], 1.1)
        with self.assertRaisesRegex(ValueError, "与音频格式匹配"):
            voice.audio_request({"prompt": "环境声", "role": "ambience", "output_path": "sound.mp3"})


class FakeClient:
    def __init__(self):
        self.uploads = []
        self.mounts = []
        self.provider = "doubao_tts"

    @staticmethod
    def clean(value):
        return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)

    def request(self, method, path, data=None, **kwargs):
        if method == "GET" and path == "/sessions/session":
            return {"agent": {"metadata": {"audio_provider": self.provider}}}
        if method == "POST" and path.endswith("/resources"):
            self.mounts.append(data)
            return {}
        if method == "GET" and "/resources?" in path:
            return {"data": self.mounts}
        raise AssertionError((method, path))

    def upload_asset(self, path):
        with zipfile.ZipFile(path) as archive:
            self.uploads.append(archive.namelist())
        return {"type": "file", "file_id": "file-1", "mount_path": "bundle.zip"}


class AudioToolTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.client = FakeClient()
        self.plan = {"workflow_version": 2, "revision": 1, "audio": {"mode": "required"}, "assets": [],
                     "_controller_budget_approval": {"caps": {"max_audio_calls": 1}},
                     "generation_jobs": [{"id": "room", "kind": "audio",
                                          "output_paths": ["assets/room.wav", "assets/room2.wav"]}]}
        for scope in (patch.object(studio_runtime, "PRIVATE", Path(temp.name)),
                      patch.dict("os.environ", {"DOUBAO_VOICE_API_KEY": "fake"}),
                      patch("speech_tool.verify_audio", return_value=4.0)):
            scope.start()
            self.addCleanup(scope.stop)

    def call(self, name, request, sha="c"*64):
        data = {"basename": "request.json", "sha256": sha, "expected_revision": 1}
        event = {"type": "agent.custom_tool_use", "id": "call-1", "name": name, "input": data}
        with patch("session_artifacts.read_json", return_value=request):
            result, _ = action_response(event, self.plan, self.client, "session")
        return json.loads(result["content"][0]["text"]), result["is_error"]

    def test_audio_budget_and_replay(self):
        req = {"prompt": "工作室环境音", "role": "ambience", "output_path": "assets/room.wav"}

        def audio(payload, headers, path):
            path.write_bytes(b"fixture")
            return {"log_id": "provider", "duration": 4}

        with patch("speech_tool.generate_audio", side_effect=audio) as provider:
            result, error = self.call("generate_audio", req)
            self.assertFalse(error)
            self.assertEqual(result["provider"], "doubao_audio")
            again, _ = self.call("generate_audio", req)
            self.assertTrue(again["reused"])
            rejected, error = self.call("generate_audio", dict(req, output_path="assets/room2.wav"), "d"*64)
        self.assertTrue(error)
        self.assertIn("Aggregate audio budget exhausted", rejected["message"])
        provider.assert_called_once()
        self.assertEqual(self.client.uploads, [["room.wav", "room.audio.json"]])

    def test_unknown_provider_write_is_not_repeated(self):
        req = {"text": "旁白"}
        with patch("speech_tool.stream_speech", side_effect=TimeoutError("timeout")) as provider:
            first, error = self.call("synthesize_speech", req)
            again, _ = self.call("synthesize_speech", req)
        self.assertTrue(error)
        self.assertEqual(first["status"], "submission_unknown")
        self.assertEqual(first["request_id"], again["request_id"])
        provider.assert_called_once()

    def test_speech_tool_uses_legacy_only_for_old_snapshot(self):
        self.client.provider = None
        with patch("speech_tool._legacy_speech", return_value={"status": "completed"}) as legacy:
            self.call("synthesize_speech", {"text": "旧旁白"})
        legacy.assert_called_once()
