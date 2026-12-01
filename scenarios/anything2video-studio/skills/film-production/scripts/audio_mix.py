"""Deterministic audio segments sharing source trim/rate with their video shots."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess


def run(args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=600)
    if result.returncode: raise ValueError(result.stderr[-2000:])
    return result


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def tempo(rate):
    pieces=[]
    while rate < .5: pieces.append("atempo=0.5"); rate /= .5
    while rate > 2: pieces.append("atempo=2"); rate /= 2
    pieces.append("atempo="+str(rate))
    return ",".join(pieces)


def segments(edit):
    fps=edit["fps"]; cursor=0; shots={}; output=[]
    for shot in edit["shots"]:
        if shot.get("shot_id") in shots: raise ValueError("Duplicate edit shot_id")
        if shot.get("shot_id"): shots[shot["shot_id"]]=(shot,cursor)
        cursor+=shot["frames"]
    ids=set()
    for track in edit.get("audio_tracks",[]):
        if track.get("mute") is True: continue
        if edit.get("audio_mode")=="silent": raise ValueError("Silent intent forbids active audio tracks")
        tid=track.get("id")
        if not tid or tid in ids: raise ValueError("Audio tracks require unique IDs")
        ids.add(tid)
        item=dict(track)
        if track.get("shot_id"):
            if track["shot_id"] not in shots: raise ValueError("Unknown audio shot_id")
            shot,start=shots[track["shot_id"]]
            if any(k in track for k in ("source_start","playback_rate","start_frame","frames","path")):
                raise ValueError("Shot-linked audio inherits path/trim/rate/frames; use independent segments for other sounds")
            item.update(path=shot["path"],asset_id=shot.get("asset_id"),source_start=shot.get("source_start",0),
                        playback_rate=shot.get("playback_rate",1),start_frame=start,
                        frames=shot["frames"]-shot.get("freeze_tail_frames",0),sha256=shot.get("sha256"))
        item.setdefault("source_start",0);item.setdefault("playback_rate",1);item.setdefault("start_frame",0)
        item.setdefault("frames",cursor-item["start_frame"]);item.setdefault("gain_db",0)
        if not item.get("path") or not number(item["source_start"]) or item["source_start"]<0 or not number(item["playback_rate"]) or item["playback_rate"]<=0:
            raise ValueError("Invalid audio source mapping")
        if type(item["frames"]) is not int or type(item["start_frame"]) is not int or not 0<=item["start_frame"]<item["start_frame"]+item["frames"]<=cursor:
            raise ValueError("Audio segment lies outside the timeline")
        if not number(item["gain_db"]): raise ValueError("Audio gain must be finite dB")
        for key in ("fade_in_frames","fade_out_frames"):
            item.setdefault(key,0)
            if type(item[key]) is not int or not 0<=item[key]<=item["frames"]: raise ValueError("Invalid audio fade")
        previous=-1
        for point in item.get("envelope",[]):
            if type(point.get("frame")) is not int or not previous<point["frame"]<=item["frames"] or not number(point.get("gain_db")):
                raise ValueError("Envelope needs increasing relative frames and finite dB")
            previous=point["frame"]
        output.append(item)
    for stem in output:
        members=set(stem.get("contains_asset_ids",[]))
        if any(other is not stem and other.get("asset_id") in members for other in output):
            raise ValueError("Mixed stem duplicates one of its included source assets")
    return output


def envelope(points,fps):
    if not points:return "0"
    expression=str(points[-1]["gain_db"])
    for a,b in reversed(list(zip(points,points[1:]))):
        lo,hi=a["frame"]/fps,b["frame"]/fps
        value=f"({a['gain_db']}+({b['gain_db']-a['gain_db']})*(t-{lo})/{hi-lo})"
        expression=f"if(lt(t,{hi}),{value},{expression})"
    return f"if(lt(t,{points[0]['frame']/fps}),{points[0]['gain_db']},{expression})"


def mix(edit,project,output):
    if edit.get("audio") and edit.get("audio_tracks"):
        raise ValueError("Choose legacy audio bed or audio_tracks, not both")
    tracks=segments(edit);fps=edit["fps"];duration=sum(s["frames"] for s in edit["shots"])/fps
    manifest = project / "manifest.json"
    plan = json.loads(manifest.read_text()) if manifest.exists() else {}
    windows = speech_windows(edit, plan, project)
    if not tracks:return None
    ffmpeg=os.environ.get("FFMPEG_BINARY","ffmpeg")
    command=[ffmpeg,"-y","-v","error","-filter_complex_threads","1"]
    filters=[];labels=[]
    for i,track in enumerate(tracks):
        path=project/track["path"]
        sha=hashlib.sha256(path.read_bytes()).hexdigest()
        if track.get("sha256") and sha!=track["sha256"]: raise ValueError("Audio input changed: "+track["id"])
        track["source_sha256"]=sha
        info=json.loads(run([os.environ.get("FFPROBE_BINARY","ffprobe"),"-v","error","-show_streams","-show_format","-of","json",str(path)]).stdout)
        if not any(s["codec_type"]=="audio" for s in info["streams"]): raise ValueError("Audio source has no track: "+track["id"])
        needed=track["frames"]/fps*track["playback_rate"]
        source_duration=float(info["format"]["duration"])
        if not number(source_duration) or source_duration<=0:
            raise ValueError("Audio source has no finite duration: "+track["id"])
        source_end=track["source_start"]+needed
        if not track.get("loop") and source_duration+1/fps<source_end:
            raise ValueError("Audio source shorter than selected range: "+track["id"])
        if track.get("loop"):
            # A finite repeat count lets old FFmpeg builds finish reading
            # even when a downstream trim does not propagate EOF.
            repeats=max(0,math.ceil(source_end/source_duration)-1)
            if repeats:
                command += ["-stream_loop",str(repeats)]
        command += ["-i",str(path)]
        gain=f"pow(10,({track['gain_db']}+{envelope(track.get('envelope',[]),fps)})/20)"
        for voice in tracks:
            if voice.get("role") not in track.get("duck_under",[]):continue
            start=max(0,(voice["start_frame"]-track["start_frame"])/fps)
            end=min(track["frames"]/fps,(voice["start_frame"]+voice["frames"]-track["start_frame"])/fps)
            if end<=start:continue
            duck_db=track.get("duck_gain_db",-9)
            if not number(duck_db) or duck_db>0:raise ValueError("Ducking gain must be finite nonpositive dB")
            ramp=.12;factor=10**(duck_db/20)
            duck=f"if(lt(t,{max(0,start-ramp)}),1,if(lt(t,{start}),1+({factor}-1)*(t-{max(0,start-ramp)})/{min(ramp,start) or ramp},if(lt(t,{end}),{factor},if(lt(t,{end+ramp}),{factor}+(1-{factor})*(t-{end})/{ramp},1))))"
            gain=f"({gain})*({duck})"
        length=track["frames"]/fps;start=track["source_start"]
        chain=f"[{i}:a]atrim=start={start}:duration={needed},asetpts=PTS-STARTPTS,{tempo(track['playback_rate'])},aresample=48000,aformat=channel_layouts=stereo,volume='{gain}':eval=frame"
        if track["fade_in_frames"]:chain+=f",afade=t=in:d={track['fade_in_frames']/fps}"
        if track["fade_out_frames"]:chain+=f",afade=t=out:st={length-track['fade_out_frames']/fps}:d={track['fade_out_frames']/fps}"
        chain+=f",apad,atrim=duration={length},adelay={track['start_frame']/fps*1000}:all=1[a{i}]"
        filters.append(chain);labels.append(f"[a{i}]")
    filters.append("".join(labels)+f"amix=inputs={len(labels)}:normalize=0:duration=longest,apad,atrim=duration={duration}[mix]")
    command += ["-filter_complex",";".join(filters),"-map","[mix]","-t",str(duration),
                "-ar","48000","-ac","2","-c:a","pcm_s24le",str(output)]
    run(command)
    receipt={"speech_windows":windows,"duration_seconds":duration,"fps":fps,"tracks":tracks,"output_sha256":hashlib.sha256(output.read_bytes()).hexdigest()}
    return receipt


def speech_windows(edit, plan, project):
    """Resolve source-clock utterances against the same tracks used by FFmpeg."""
    narration = plan.get("presentation", {}).get("narration", {})
    required = set(narration.get("speech_asset_ids", [])) if narration.get("mode") == "required" else set()
    assets = {a["id"]: a for a in plan.get("assets", [])}
    receipts = {}
    for rid in narration.get("receipt_asset_ids", []):
        asset = assets[rid]
        data = (project / asset["path"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != asset.get("sha256"):
            raise ValueError("Speech receipt changed: " + rid)
        receipt = json.loads(data)
        receipts[receipt["audio_sha256"]] = receipt
    for track in edit.get("audio_tracks", []):
        if track.get("mute") and (track.get("speech_interval") is not None or
                                  (track.get("required") and track.get("role") in ("dialogue", "narration"))):
            raise ValueError("Required speech track muted: " + track["id"])
    windows = []
    covered = set()
    fps = edit["fps"]
    for t in segments(edit):
        aid = t.get("asset_id")
        span = t.get("speech_interval")
        if aid not in required and span is None and not (t.get("required") and t.get("role") in ("dialogue", "narration")):
            continue
        if t.get("role") not in ("narration", "dialogue") or t.get("loop"):
            raise ValueError("Required speech needs a dialogue/narration track: " + t["id"])
        digest = hashlib.sha256((project / t["path"]).read_bytes()).hexdigest()
        asset = assets.get(aid, {})
        if asset.get("sha256", digest) != digest or asset.get("path", t["path"]) != t["path"]:
            raise ValueError("Speech source changed: " + t["id"])
        if aid in required and narration.get("source") == "tts":
            receipt = receipts.get(digest, {})
            if receipt.get("full_decode_pass") is not True or t["playback_rate"] != 1:
                raise ValueError("Missing natural-rate decoded TTS evidence: " + t["id"])
            if receipt.get("timing_source") == "decoded_full_audio":
                span = [0, receipt.get("duration_seconds")]
            else:
                span = [receipt.get("first_spoken_start_seconds"), receipt.get("last_spoken_end_seconds")]
        if not isinstance(span, list) or len(span) != 2 or not all(number(v) for v in span) or not 0 <= span[0] < span[1]:
            raise ValueError("Record a complete source speech_interval in seconds: " + t["id"])
        start, end = [(v - t["source_start"]) / t["playback_rate"] for v in span]
        if start < -1e-6 or end > t["frames"]/fps + 1e-6:
            raise ValueError("Adopted interval truncates speech: " + t["id"])
        offset = t["start_frame"]/fps
        windows.append(dict(id=t["id"], start=offset+start, end=offset+end,
                            expected=t.get("expected_ending", ""), source_sha256=digest,
                            narrator=t.get("narrator_id", "main") if t.get("role") == "narration" else None))
        covered.add(aid)
    if required - covered:
        raise ValueError("Missing required speech tracks: " + ", ".join(sorted(required - covered)))
    return windows
