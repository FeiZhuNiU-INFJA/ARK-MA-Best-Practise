"""Build Seed3D reconstruction requests. Model IDs also identify historical receipts."""
import re

MODELS = {
    "image": "doubao-seedream-5-5-261028",
    "video": "doubao-seedance-2-5-260628",
    "mesh": "doubao-seed3d-2-0-260328",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, allowed):
    require(isinstance(obj, dict), "Expected an object")
    unknown = obj.keys() - set(allowed.split())
    require(not unknown, "Unsupported fields: " + ", ".join(sorted(unknown)))


def integer(value, minimum, maximum):
    return type(value) is int and minimum <= value <= maximum


def option(options, key, choices):
    if key in options:
        require(options[key] in choices, f"Unsupported {key}: {options[key]}")


def build_request(request, refs, *, existing_task=False):
    require(request.get("kind") == "mesh", "图像请使用 MA 内置 GenImage，视频请使用 GenVideo")
    fields(request, "kind mode references options output_path")
    output = request["output_path"]
    require(isinstance(output, str) and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]{0,179}", output)
            and not {".", ".."} & set(output.split("/")) and "//" not in output,
            "Use a project-relative ASCII output_path")
    require(len(refs) == 1 and refs[0][0] == "reference_image", "Seed3D requires one reference image")
    mode = request["mode"]
    options = request.get("options", {})
    fields(options, "file_format subdivision_level")
    file_format = options.get("file_format", "glb")
    if existing_task:
        option(options, "file_format", ("glb", "obj", "usd", "usdz"))
    else:
        require(file_format == "glb", "Seed3D 新任务只接受 file_format=glb，供 Three.js 加载")
    option(options, "subdivision_level", ("low", "medium", "high"))
    require(mode == "reconstruct" and output.endswith(".zip"),
            "Seed3D reconstruct requires one reference image and a .zip output path")
    # Ark accepted the documented top-level fields but applied its default
    # density in the live probe. The documented text form applies both flags.
    density = options.get("subdivision_level", "medium")
    content = [
        {"type": "text", "text": f"--subdivisionlevel {density} --fileformat {file_format}"},
        {"type": "image_url", "image_url": {"url": refs[0][1]}},
    ]
    return "/contents/generations/tasks", {"model": MODELS["mesh"], "content": content}
