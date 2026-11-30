"""MA成片解码、声音来源与实际混入核对；不调用语音识别模型。"""
import argparse
import array
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import wave
import numpy as np
from audio_source_verification import verify_sources


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--video",type=Path,required=True)
    p.add_argument("--evidence",type=Path,required=True)
    p.add_argument("--work-dir",type=Path,required=True)
    text_group=p.add_mutually_exclusive_group()
    text_group.add_argument("--required-text",help="单句原文或JSON字符串数组；省略时使用当前声音job原文")
    text_group.add_argument("--required-text-file",type=Path,help="原文JSON字符串数组文件的真实路径")
    p.add_argument("--audio-map",type=Path,required=True)
    p.add_argument("--audio-policy", choices=("speech", "native_bed", "user_silent"), default="speech")
    p.add_argument("--fps",required=True)
    for key in ("count","width","height"):
        p.add_argument("--"+key,type=int,required=True)
    a=p.parse_args()
    a.evidence.mkdir(parents=True,exist_ok=True)
    a.work_dir.mkdir(parents=True,exist_ok=True)
    commands=[]

    def run(name,args):
        log=a.evidence / (name+".log")
        with log.open("w") as stream:
            process=subprocess.run([str(item) for item in args],stdout=stream,stderr=subprocess.STDOUT)
        commands.append({"command":[str(item) for item in args],"exit_code":process.returncode,"log":str(log)})
        if process.returncode:
            raise RuntimeError(f"exit_code={process.returncode}; full_log={log}")
        return log

    probe=json.loads(run("ffprobe",["ffprobe","-v","error","-count_frames","-show_streams",
                                    "-show_format","-of","json",a.video]).read_text())
    videos=[stream for stream in probe.get("streams",[]) if stream.get("codec_type")=="video"]
    audios=[stream for stream in probe.get("streams",[]) if stream.get("codec_type")=="audio"]
    if len(videos)!=1 or not audios:
        raise ValueError("最终须有唯一视频流和真实音轨")
    video=videos[0]
    if (int(video["nb_read_frames"])!=a.count or (video["width"],video["height"])!=(a.width,a.height)
            or Fraction(video["avg_frame_rate"])!=Fraction(a.fps)):
        raise ValueError("成片真实帧数、尺寸或fps不符")
    run("full-decode",["ffmpeg","-nostdin","-v","error","-xerror","-err_detect","explode",
                       "-i",a.video,"-f","null","-"])
    working=a.work_dir / "final-mix.wav"
    run("decode-audio",["ffmpeg","-nostdin","-v","error","-i",a.video,"-map","0:a:0",
                        "-ac",1,"-ar",48000,"-c:a","pcm_s16le",working])
    with wave.open(str(working),"rb") as audio:
        samples=array.array("h",audio.readframes(audio.getnframes()))
    if not samples:
        raise ValueError("最终音轨无解码样本")
    rms=(sum(sample*sample for sample in samples)/len(samples))**.5
    if rms<20 and a.audio_policy != "user_silent":
        raise ValueError("最终音轨实测静音")
    video_duration=Fraction(a.count)/Fraction(a.fps)
    audio_duration=Fraction(len(samples),48000)
    audio_duration_tolerance=Fraction(2048,48000)
    if abs(audio_duration-video_duration)>audio_duration_tolerance:
        raise ValueError("最终音轨未按视频总长保存："
                         f"video={float(video_duration):.6f}s; "
                         f"decoded_audio={float(audio_duration):.6f}s; "
                         f"codec_padding_tolerance={float(audio_duration_tolerance):.6f}s")
    audio_map=json.loads(a.audio_map.read_text())
    digest=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if a.audio_policy != "speech":
        required = (json.loads(a.required_text_file.read_text()) if a.required_text_file else
                    json.loads(a.required_text) if a.required_text and a.required_text.lstrip().startswith("[") else
                    [a.required_text] if a.required_text else [])
        mixes, mapping = verify_sources(a.audio_map, a.audio_policy,
            np.asarray(samples, dtype=np.float64), video_duration, a.work_dir, run, digest, required)
        report = {
            "observed_at": datetime.now(timezone.utc).isoformat(), "technical_status": "pass",
            "source_and_mix_status": "pass", "content_status": "pending",
            "video": str(a.video), "video_sha256": digest(a.video),
            "frames": a.count, "fps": a.fps, "width": a.width, "height": a.height,
            "audio_rms_s16": rms, "audio_samples": len(samples),
            "video_duration_exact_s": str(video_duration),
            "decoded_audio_duration_exact_s": str(audio_duration),
            "audio_duration_tolerance_exact_s": str(audio_duration_tolerance),
            "audio_timeline_coverage_status": "pass", "audio_policy": a.audio_policy,
            "audio_map": str(a.audio_map), "audio_map_sha256": digest(a.audio_map),
            "requirement_evidence": mapping["requirement_evidence"],
            "mix_checks": mixes, "required_checks": [], "required_text_source": "no_required_speech",
            "voice_origin": "not_applicable", "subtitle_content_status": "not_applicable_to_speech",
            "subtitle_alignment_status": "not_applicable_to_speech",
            "commands": commands, "natural_delivery_status": "not_applicable_to_speech",
            "visual_status": "not_requested", "visual_review": "not_requested",
            "scope": "完整解码/真实声音来源混入或明确用户静音；不证明美学及无对白听测",
        }
        path = a.evidence / "final-verification.json"
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
        print(json.dumps({"report_path": str(path), **report}, ensure_ascii=False))
        return
    native="native_speech_result" in audio_map
    result_key="native_speech_result" if native else "narration_result"
    result_path=Path(audio_map[result_key])
    digest=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if digest(result_path)!=audio_map[result_key+"_sha256"]:
        raise ValueError("当前音频映射与声音结果哈希不符")
    result=json.loads(result_path.read_text())
    if not native and result["provider"].get("resource_id")!="seed-tts-2.0":
        raise ValueError("代码语音只能来自豆包TTS2.0")
    if native:
        if result["contract_version"]!="a2v.native-speech/1" or result["provider"].get("model_id")!="doubao-seedance-2-5":
            raise ValueError("人物声音须有当前Seedance2.5原生来源")
        origin=result["origin"]
        if digest(origin["video_result_path"])!=origin["video_result_sha256"] or digest(origin["source_video"])!=origin["source_video_sha256"]:
            raise ValueError("原生声音结果或原始视频字节改变")
        original=a.work_dir / "native-origin.wav"
        run("native-origin-decode",["ffmpeg","-nostdin","-v","error","-i",origin["source_video"],
            "-map","0:a:0","-af",f"atrim=start={float(Fraction(origin['source_start_exact_s'])):.12f}:end={float(Fraction(origin['source_end_exact_s'])):.12f},asetpts=PTS-STARTPTS",
            "-ac","1","-ar","48000","-c:a","pcm_s16le",original])
        if digest(original)!=origin["audio_sha256"] or digest(origin["audio_path"])!=origin["audio_sha256"]:
            raise ValueError("原生映射WAV不是当前源视频实际音频")
    lines={line["line_id"]:line for line in result["normalized_job"]["lines"]}
    if a.required_text_file is not None:
        required=json.loads(a.required_text_file.read_text())
    elif a.required_text is not None:
        required=json.loads(a.required_text) if a.required_text.lstrip().startswith("[") else [a.required_text]
    else:
        required=[line["display_text"] for line in result["normalized_job"]["lines"]]
    if not isinstance(required,list) or any(not isinstance(text,str) for text in required):
        raise ValueError("必说文本输入须为原文字符串数组")
    units={unit["asset"]["asset_id"]:unit for unit in result["units"]}
    final_samples=np.asarray(samples,dtype=np.float64)
    mixes=[]
    consumed=[]
    for index,event in enumerate(audio_map["events"]):
        unit=units[event["asset_id"]]
        if not native and (unit["content_check"]["status"]!="confirmed" or unit["alignment"]["status"]!="confirmed"):
            raise ValueError("豆包服务文字或句界尚未通过")
        if native and (unit["content_check"]["status"]!="pending" or unit["alignment"]["status"]!="measured"):
            raise ValueError("未核听原生对白须如实保留内容pending")
        if digest(event["asset_path"])!=event["asset_sha256"] or event["asset_sha256"]!=unit["asset"]["sha256"]:
            raise ValueError("混音源与当前声音结果字节不符")
        if event.get("rate","1/1")!="1/1":
            raise ValueError("当前混入验证要求已登记的正常读速")
        src=event["source_samples"]
        ref=a.work_dir / f"voice-{index}.wav"
        run(f"voice-{index}-decode",["ffmpeg","-nostdin","-v","error","-i",event["asset_path"],
            "-af",f"atrim=start_sample={src['start']}:end_sample={src['end']},asetpts=PTS-STARTPTS,aresample=48000",
            "-ac",1,"-c:a","pcm_s16le",ref])
        with wave.open(str(ref),"rb") as wav:
            expected=np.frombuffer(wav.readframes(wav.getnframes()),dtype="<i2").astype(np.float64)
        start=round(Fraction(event["target_start_exact_s"])*48000)
        if start<0 or start+len(expected)>len(final_samples):
            raise ValueError("最终音轨未完整容纳已登记语音范围")
        best=0.0
        best_lag=None
        # AAC与重采样通路可能有微小时差；记录观测，不改变交付映射。
        for lag in range(-1024,1025,16):
            lo=max(0,-start-lag)
            hi=min(len(expected),len(final_samples)-start-lag)
            if hi-lo<4800:
                continue
            x=expected[lo:hi]
            y=final_samples[start+lag+lo:start+lag+hi]
            active=np.abs(x)>100
            if np.count_nonzero(active)<2400:
                continue
            x=x[active]-np.mean(x[active])
            y=y[active]-np.mean(y[active])
            denominator=float(np.linalg.norm(x)*np.linalg.norm(y))
            correlation=float(np.dot(x,y)/denominator) if denominator else 0.0
            if correlation>best:
                best,best_lag=correlation,lag
        if best<0.45:
            raise ValueError(f"未在最终音轨确认当前主声混入: event={event['event_id']}, correlation={best}")
        mixes.append({"event_id":event["event_id"],"asset_sha256":event["asset_sha256"],
                      "correlation":best,"lag_samples_48000":best_lag,"status":"pass"})
        consumed.extend(lines[lid]["display_text"] for lid in event["line_ids"])
    if consumed!=required:
        raise ValueError("最终声音来源映射未按顺序覆盖必说原文")
    checks=[{"required_text":text,"source_status":"pending" if native else "confirmed","audio_listening_status":"pending",
             "method":"原生请求原文/实际音频样本映射与成片相关性；未核听或转写" if native else "豆包服务文字/样本映射与当前最终音轨相关性",
             "scope":"source_and_mix_proven_not_independent_pronunciation_check"} for text in required]
    report={"observed_at":datetime.now(timezone.utc).isoformat(),"technical_status":"pass",
            "content_status":"pending","source_and_mix_status":"pass",
            "video":str(a.video),"video_sha256":hashlib.sha256(a.video.read_bytes()).hexdigest(),
            "frames":a.count,"fps":a.fps,"width":a.width,"height":a.height,
            "audio_rms_s16":rms,"audio_samples":len(samples),
            "video_duration_exact_s":str(video_duration),
            "decoded_audio_duration_exact_s":str(audio_duration),
            "audio_duration_tolerance_exact_s":str(audio_duration_tolerance),
            "audio_timeline_coverage_status":"pass",
            "audio_map":str(a.audio_map),"audio_map_sha256":digest(a.audio_map),
            "mix_checks":mixes,"required_checks":checks,
            "required_text_source":"explicit_file" if a.required_text_file is not None else
                                   "explicit_text" if a.required_text is not None else "current_voice_job",
            "voice_origin":"seedance_native" if native else "doubao_tts_2",
            "subtitle_content_status":"pending" if native else "service_text_confirmed",
            "subtitle_alignment_status":"audio_activity_window_only" if native else "service_timestamps_confirmed",
            "commands":commands,"natural_delivery_status":"pending",
            "visual_status":"not_requested","visual_review":"not_requested"}
    path=a.evidence / "final-verification.json"
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"report_path":str(path),"technical_status":report["technical_status"],
                      "content_status":report["content_status"],
                      "source_and_mix_status":report["source_and_mix_status"],
                      "visual_status":report["visual_status"],
                      "visual_review":report["visual_review"]},ensure_ascii=False))


if __name__=="__main__":
    main()
