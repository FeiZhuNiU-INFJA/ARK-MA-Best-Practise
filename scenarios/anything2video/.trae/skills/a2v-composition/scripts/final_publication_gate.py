"""只核当前正常code2video末处理与同字节成片技术证据；无回执不能发布final。"""
import hashlib
import json
from pathlib import Path


def sha(path):
    path = Path(path)
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def final_gate(video_path, code2video_result_path, verification_path, sfx_verification_path=None):
    video = Path(video_path).resolve(strict=True)
    result_path = Path(code2video_result_path).resolve(strict=True)
    verification_path = Path(verification_path).resolve(strict=True)
    result = json.loads(result_path.read_text())
    if result.get("contract_version") != "a2v.final-result/1" or result.get("technical_status") != "pass":
        raise ValueError("没有正常code2video末处理通过回执，只能交draft")
    processing = result.get("code2video_pass")
    if (not isinstance(processing, dict) or processing.get("contract_version") != "a2v.code2video-final-pass/1"
            or processing.get("status") != "pass" or processing.get("implementation") != "ffmpeg_frame_pipeline"):
        raise ValueError("code2video末处理未完成或缺真实回执，只能交draft")
    encoder = Path(result["encoder_path"]).resolve(strict=True)
    normal_encoder = Path(__file__).with_name("encode_final.py").resolve(strict=True)
    if encoder != normal_encoder or sha(encoder) != result["encoder_sha256"]:
        raise ValueError("末处理不是当前正常入口或入口字节已改变，只能交draft")
    spec_path = Path(result["spec_path"])
    if sha(spec_path) != result["spec_sha256"]:
        raise ValueError("末处理输入spec已改变，只能交draft")
    spec = json.loads(spec_path.read_text())
    if spec.get("contract_version") != "a2v.final-encode/1":
        raise ValueError("末处理spec合同不符，只能交draft")
    base = Path(result["base_video"]).resolve(strict=True)
    if (Path(spec["base_video"]).resolve(strict=True) != base or sha(base) != result["base_sha256"]
            or spec["base_sha256"] != result["base_sha256"]
            or Path(processing["input_video"]).resolve(strict=True) != base
            or processing["input_sha256"] != result["base_sha256"]):
        raise ValueError("末处理当前输入底片/字节不符，只能交draft")
    actual_sha = sha(video)
    if (Path(result["output"]).resolve(strict=True) != video or result["sha256"] != actual_sha
            or Path(processing["output_video"]).resolve(strict=True) != video
            or processing["output_sha256"] != actual_sha):
        raise ValueError("交付视频不是末处理实际输出，只能交draft")
    operations = processing.get("operations")
    required_operations = {"exact_frame_timeline", "frame_rate_and_pixel_format", "sample_level_audio_mix"}
    if not isinstance(operations, list) or not required_operations.issubset(operations):
        raise ValueError("末处理没有完整视频帧/样本处理证据，只能交draft")
    commands = result.get("commands")
    if not isinstance(commands, list) or not commands or any(row.get("exit_code") != 0 for row in commands):
        raise ValueError("末处理实际命令未全部通过，只能交draft")
    encode_commands = []
    for row in commands:
        log = Path(row["log"]).resolve(strict=True)
        if not log.is_file():
            raise ValueError("末处理完整日志缺失，只能交draft")
        command = row.get("command")
        if (isinstance(command, list) and command and command[0] == "ffmpeg"
                and command[-1] == str(video) and "-filter_complex" in command):
            encode_commands.append(command)
    if len(encode_commands) != 1 or not any("trim=end_frame=" in arg for arg in encode_commands[0]):
        raise ValueError("没有本次实际视频代码处理命令，只能交draft")
    for path_key, hash_key in (("audio_master_path", "audio_master_sha256"),
                               ("audio_float_master_path", "audio_float_master_sha256")):
        if sha(result[path_key]) != result[hash_key]:
            raise ValueError("末处理实际音频主轨改变，只能交draft")
    for prefix in ("audio_map", "sfx_map"):
        path = result.get(prefix + "_path")
        if path is not None and sha(path) != result[prefix + "_sha256"]:
            raise ValueError("末处理当前声音映射改变，只能交draft")
    subtitles = result.get("subtitles")
    if subtitles is not None and sha(subtitles["ass_path"]) != subtitles["ass_sha256"]:
        raise ValueError("末处理当前字幕改变，只能交draft")
    verification = json.loads(verification_path.read_text())
    if (verification.get("technical_status") != "pass" or verification.get("source_and_mix_status") != "pass"
            or Path(verification["video"]).resolve(strict=True) != video
            or verification["video_sha256"] != actual_sha):
        raise ValueError("末处理同字节视频尚未通过完整技术/声音核验，只能交draft")
    if verification.get("test_fixture_only"):
        raise ValueError("人工核验fixture不能发布真实final，只能交draft")
    sfx_evidence = None
    if result.get("sfx_map_path") is not None:
        if sfx_verification_path is None:
            raise ValueError("当前独立音效缺最终混入核验，只能交draft")
        sfx_path = Path(sfx_verification_path).resolve(strict=True)
        sfx = json.loads(sfx_path.read_text())
        if (sfx.get("contract_version") != "a2v.sfx-mix-verification/1" or sfx.get("technical_status") != "pass"
                or sfx["video_sha256"] != actual_sha or sfx["sfx_map_sha256"] != result["sfx_map_sha256"]
                or sfx["final_result_sha256"] != sha(result_path)):
            raise ValueError("当前音效核验与末处理视频不符，只能交draft")
        sfx_evidence = {"path": str(sfx_path), "sha256": sha(sfx_path)}
    return {"contract_version": "a2v.final-eligibility/1", "status": "pass",
            "code2video_result_path": str(result_path), "code2video_result_sha256": sha(result_path),
            "verification_path": str(verification_path), "verification_sha256": sha(verification_path),
            "video_path": str(video), "video_sha256": actual_sha,
            "code2video_pass": processing,
            "sfx_verification": sfx_evidence,
            "scope": "当前正常末处理回执/命令/源/输出与同字节技术报告；不证明美学或核听"}
