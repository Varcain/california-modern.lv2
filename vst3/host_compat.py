"""Adapt a build-local copy of DPF to the public VST3 parameter IDs."""
from pathlib import Path
import sys

source, dest = map(Path, sys.argv[1:])
host = Path("src/DistrhoPluginVST3.cpp")
text = (source/host).read_text()


def replace(line, replacement, expected=1):
    global text
    if text.count(line) != expected:
        raise SystemExit("Unexpected VST3 host adapter. Use the DPF revision from the Makefile.")
    text = text.replace(line, replacement)


# Omit the latency meter from enumeration while retaining host compensation.
replace("return vst3->getParameterCount();", "return vst3->getParameterCount() - 1;")
replace("return vst3->getParameterInfo(param_idx, param_info);",
        """if (param_idx < 0 || param_idx >= vst3->getParameterCount() - 1)
            return V3_INVALID_ARG;
        return vst3->getParameterInfo(param_idx + 1, param_info);""")

# Keep Output at public ID 9 and Bypass at ID 10. DPF indexes controls
# consecutively after latency, so translate IDs only at the host boundary.
# Skip reserved ID 8 and out-of-range IDs in both processing passes.
replace("info->param_id = rindex;", "info->param_id = rindex >= 8 ? rindex + 1 : rindex;")
replace("const v3_param_id rindex = v3_cpp_obj(queue)->get_param_id(queue);",
        """const v3_param_id id = v3_cpp_obj(queue)->get_param_id(queue);
                if (id == 8) continue;
                const v3_param_id rindex = id >= 9 ? id - 1 : id;""", 2)
replace("DISTRHO_SAFE_ASSERT_UINT_BREAK(rindex < fVst3ParameterCount, rindex);",
        "if (rindex >= fVst3ParameterCount) continue;", 2)
replace("DISTRHO_SAFE_ASSERT_RETURN(outparamsptr != nullptr,);",
        "if (outparamsptr == nullptr) return;")
replace("kVst3InternalParameterCount + i, normalized, offset",
        "kVst3InternalParameterCount + (i >= 7 ? i + 1 : i), normalized, offset")

# The UI sends internal indices, including for the gesture boundaries.
replace("edit(fComponentHandler, rindex)",
        "edit(fComponentHandler, rindex >= 8 ? rindex + 1 : rindex)", 2)
replace("perform_edit(fComponentHandler, rindex, normalized)",
        "perform_edit(fComponentHandler, rindex >= 8 ? rindex + 1 : rindex, normalized)")

for method, invalid in (
    ("getParameterStringForValue", "V3_INVALID_ARG"),
    ("getParameterValueForString", "V3_INVALID_ARG"),
    ("normalizedParameterToPlain", "0.0"),
    ("plainParameterToNormalized", "0.0"),
    ("getParameterNormalized", "0.0"),
    ("setParameterNormalized", "V3_INVALID_ARG"),
):
    replace(f"return vst3->{method}(index",
            f"if (index == 8 || index > 10) return {invalid};\n"
            f"        return vst3->{method}(index >= 9 ? index - 1 : index")

(dest/host).parent.mkdir(parents=True, exist_ok=True)
(dest/host).write_text(text)
main = "DistrhoPluginMain.cpp"
(dest/main).write_bytes((source/main).read_bytes())
