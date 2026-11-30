"""从已核原片制作飞书播放派生版；只在MA运行，保原片和全时间线。"""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess

LIMIT_BYTES = 50_000_000
TARGET_BYTES = 28_000_000


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(command, directory, label, commands):
    stdout, stderr = directory / (label + ".stdout"), directory / (label + ".stderr")
    with stdout.open("wb") as out, stderr.open("wb") as err:
        result = subprocess.run(command, stdout=out, stderr=err, check=False)
    commands.append({"command": command, "exit_code": result.returncode,
                     "stdout_path": str(stdout), "stderr_path": str(stderr)})
    if result.returncode:
        raise RuntimeError(f"飞书播放版实际调用失败，保完整日志：{stderr}")
    return stdout


def probe(path, directory, label, commands):
    result = run(["ffprobe", "-v", "error", "-count_frames", "-show_streams",
                  "-show_format", "-of", "json", str(path)], directory, label, commands)
    return json.loads(result.read_text())


def packets(path, directory, label, commands):
    result = run(["ffprobe", "-v", "error", "-show_packets", "-show_data_hash", "sha256",
                  "-show_entries", "packet=stream_index,size,pts_time,duration_time,data_hash",
                  "-of", "json", str(path)], directory, label, commands)
    return json.loads(result.read_text()).get("packets", [])


def identity(path):
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha(path)}


def video_stream(data):
    streams = [s for s in data.get("streams", []) if s.get("codec_type") == "video"]
    if len(streams) != 1 or streams[0].get("disposition", {}).get("attached_pic"):
        raise ValueError("飞书播放版要求当前原片只有一个完整主视频流")
    return streams[0]


def copied_streams(data):
    return [s for s in data.get("streams", []) if s.get("codec_type") in ("audio", "subtitle")]


def check_copied(before, after, source_packets, output_packets):
    a, b = copied_streams(before), copied_streams(after)
    if len(a) != len(b):
        raise ValueError("飞书播放版音轨或字幕轨数量改变")
    evidence = []
    for original, derived in zip(a, b):
        fields = ("codec_type", "codec_name", "sample_rate", "channels", "channel_layout")
        if any(original.get(k) != derived.get(k) for k in fields):
            raise ValueError("飞书播放版音轨或字幕编码/声道改变")
        old = [p for p in source_packets if p["stream_index"] == original["index"]]
        new = [p for p in output_packets if p["stream_index"] == derived["index"]]
        if len(old) != len(new) or not old:
            raise ValueError("飞书播放版未完整保留原轨数据包")
        tolerance = max(float(Fraction(original["time_base"])),
                        float(Fraction(derived["time_base"]))) + 0.000001
        for x, y in zip(old, new):
            if (x.get("data_hash") != y.get("data_hash") or not x.get("data_hash")
                    or x.get("size") != y.get("size")
                    or any(abs(float(x.get(k, 0)) - float(y.get(k, 0))) > tolerance
                           for k in ("pts_time", "duration_time"))):
                raise ValueError("飞书播放版音轨或字幕包字节/时戳改变")
        evidence.append({"source_index": original["index"], "output_index": derived["index"],
                         "codec_type": original["codec_type"], "packet_count": len(old),
                         "payload_and_timestamps_preserved": True})
    return evidence


def prepare_playback(source, directory):
    """返回原片身份及可选派生版；directory须为本任务未占用版本目录。"""
    source, directory = Path(source).resolve(strict=True), Path(directory).resolve()
    original = identity(source)
    receipt = {"contract_version": "a2v.feishu-playback/1", "status": "complete",
               "threshold_bytes": LIMIT_BYTES, "target_bytes": TARGET_BYTES,
               "source": original, "source_unchanged": True, "derivative": None,
               "feishu_preferred_filename": "final.mp4", "commands": []}
    if original["bytes"] < LIMIT_BYTES:
        return receipt
    directory.mkdir(parents=True, exist_ok=False)
    commands = receipt["commands"]
    try:
        before = probe(source, directory, "source-probe", commands)
        v = video_stream(before)
        duration = float(v["duration"])
        count = int(v["nb_read_frames"])
        if duration <= 0 or count <= 0:
            raise ValueError("原片缺可测完整时长/帧数")
        source_packets = packets(source, directory, "source-packets", commands)
        indices = {s["index"] for s in copied_streams(before)}
        copied_bytes = sum(int(p["size"]) for p in source_packets if p["stream_index"] in indices)
        # 两遍码率按完整片长分配，容器/索引预留不减少尺寸、fps或时长。
        budget = TARGET_BYTES - copied_bytes - max(512_000, count * 64)
        bitrate = int(budget * 8 / duration)
        if bitrate < 8_000:
            raise ValueError("保留全部原声音/字幕后无法分配28,000,000字节目标，需明确新合同")
        output = directory / "draft-feishu.mp4"
        common = ["ffmpeg", "-nostdin", "-y", "-v", "info", "-copyts", "-noautorotate",
                  "-i", str(source)]

        def encode(rate, version):
            passlog = str(directory / ("x264-" + version))
            video = ["-c:v:0", "libx264", "-preset", "medium", "-b:v:0", str(rate),
                     "-vsync", "0", "-passlogfile:v:0", passlog]
            # 第一遍完整消费所有视频帧；第二遍映射所有流，原音轨/字幕流拷贝。
            run(common + ["-map", "0:v:0", "-an", "-sn"] + video
                + ["-pass:v:0", "1", "-f", "null", "/dev/null"],
                directory, version + "-pass1", commands)
            run(common + ["-map", "0", "-map_metadata", "0", "-map_chapters", "0", "-c", "copy"]
                + video + ["-pass:v:0", "2", "-avoid_negative_ts", "disabled",
                           "-movflags", "+faststart", str(output)],
                directory, version + "-pass2", commands)

        encode(bitrate, "v001")
        if output.stat().st_size >= LIMIT_BYTES:
            # 只针对实测超限订正一个编码版本；原始失败大小与日志完整保留。
            receipt["oversize_correction"] = identity(output)
            output.rename(directory / "oversize-feishu.v001.mp4")
            corrected = int(bitrate * (TARGET_BYTES - copied_bytes - 512_000)
                            / max(1, receipt["oversize_correction"]["bytes"] - copied_bytes) * 0.95)
            if corrected < 8_000:
                raise ValueError("实际超限且保原轨无法分配有效视频码率")
            encode(corrected, "v002")
        derived = identity(output)
        if not 0 < derived["bytes"] < LIMIT_BYTES:
            raise ValueError("飞书播放版实测仍超限，保当前证据订正后继续")
        after = probe(output, directory, "output-probe", commands)
        w = video_stream(after)
        frame_seconds = 1 / float(Fraction(v["avg_frame_rate"]))
        same_duration = abs(float(w["duration"]) - duration) <= 0.000001
        same_origin = abs(float(w.get("start_time", 0)) - float(v.get("start_time", 0))) < frame_seconds
        same_frames = int(w["nb_read_frames"]) == count
        same_format = all(v.get(k) == w.get(k) for k in
                          ("width", "height", "sample_aspect_ratio", "display_aspect_ratio",
                           "avg_frame_rate", "pix_fmt"))
        same_rotation = ([s.get("rotation") for s in v.get("side_data_list", []) if "rotation" in s]
                         == [s.get("rotation") for s in w.get("side_data_list", []) if "rotation" in s])
        if not all((same_duration, same_origin, same_frames, same_format, same_rotation)):
            raise ValueError("飞书播放版完整时长、全帧、fps或画幅检查不通过")
        output_packets = packets(output, directory, "output-packets", commands)
        stream_checks = check_copied(before, after, source_packets, output_packets)
        run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(output), "-map", "0:v:0",
             "-map", "0:a?", "-f", "null", "/dev/null"], directory, "decode", commands)
        if identity(source) != original:
            raise ValueError("原片在制作播放版期间改变")
        receipt.update(derivative=derived, feishu_preferred_filename="final-feishu.mp4",
                       checks={"complete_decode": True, "full_duration": same_duration,
                               "full_frame_count": same_frames, "fps_and_aspect": same_format,
                               "rotation": same_rotation, "stream_origin": same_origin,
                               "audio_subtitle_packets": stream_checks, "size_below_limit": True,
                               "burned_subtitles": "preserved_by_full_frame_reencode"},
                       measurements={"source_video": v, "output_video": w,
                                     "copied_packet_bytes": copied_bytes, "video_bitrate": bitrate})
    except Exception as error:
        (directory / "failure.json").write_text(json.dumps({
            "contract_version": "a2v.feishu-playback-error/1", "error": str(error),
            "source": original, "commands": commands,
        }, ensure_ascii=False, indent=2) + "\n")
        raise
    (directory / "result.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
    return receipt
