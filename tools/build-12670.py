"""Rebuild from EndstoneMC/bedrock-data 7106cbdd3cd937f343520f03234d01b117311a91."""
import argparse
import base64
import io

import nbtlib
import hashlib
import json
import re
import runpy
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("source", type=Path)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
network = runpy.run_path("tools/convert-endstone-12660.py")["network_payload"]
helpers = runpy.run_path("tools/derive-block-meta-12660.py")
key = helpers["key"]
hashes = json.loads(Path("tools/source-12670.json").read_text())


def read(name):
    data = (args.source / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != hashes[name]:
        raise ValueError("Unexpected source " + name)
    return json.loads(data)


def emit(name, value):
    binary = isinstance(value, bytes)
    path = Path(name + "-1.26.70." + ("nbt" if binary else "json"))
    data = value if binary else (json.dumps(value, separators=(",", ":")) + "\n").encode()
    if args.check:
        if path.read_bytes() != data:
            raise ValueError("Stale file " + str(path))
    else:
        path.write_bytes(data)
    print(hashlib.sha256(data).hexdigest(), path)


def parse_states(text):
    result = {}
    if not text.startswith("{") or not text.endswith("}"):
        raise ValueError(text)
    for prop in text[1:-1].split(",") if text != "{}" else []:
        match = re.fullmatch(r"('[\w:]+'|\w+):('[^']*'|-?\d+b?)", prop)
        if not match:
            raise ValueError(prop)
        k, v = match.groups()
        k = k.strip("'")
        if k in result:
            raise ValueError(k)
        if v.startswith("'"):
            result[k] = (8, v[1:-1])
        elif v.endswith("b"):
            result[k] = (1, int(v[:-1]))
        else:
            result[k] = (3, int(v))
    return result


old = helpers["load_palette"](Path("canonical_block_states-1.26.60.nbt"))
old_ids = json.loads(Path("block_network_ids-1.26.60.json").read_text())
old_meta = json.loads(Path("block_state_meta_map-1.26.60.json").read_text())
identity = dict(zip(old_ids, map(key, old), strict=True))
legacy = dict(zip(map(key, old), old_meta, strict=True))


def metadata(entry):
    name, props = key(entry)
    if (name, props) in legacy:
        return legacy[name, props]
    states = entry["states"][1].copy()
    if name.endswith("scaffolding"):
        states.pop("bottom")
    elif name.endswith("_repeater"):
        states.pop("locked")
    elif name.endswith("_stairs"):
        name = "minecraft:stone_stairs"
    elif name.endswith("_wall"):
        name = "minecraft:andesite_wall"
    elif name.endswith("_slab"):
        name = "minecraft:andesite_double_slab" if name.endswith("_double_slab") else "minecraft:andesite_slab"
    elif name.endswith(":calcite_pillar"):
        name = "minecraft:purpur_pillar"
    elif name.endswith(":brittle_ice"):
        return states["age"][1]
    elif not states:
        return 0
    return legacy[name, json.dumps(states, sort_keys=True, separators=(",", ":"))]


blocks = read("block_palette.json")["blocks"]
ids = [b["id"] for b in blocks]
if len(set(ids)) != len(ids) or len(ids) != 25047:
    raise ValueError("Invalid palette")
payload = bytearray()
meta = []
for b in blocks:
    entry = {"name": (8, b["name"]), "states": (10, parse_states(b["states"])), "version": (3, b["version"])}
    if b["id"] in identity and identity[b["id"]] != key(entry):
        raise ValueError(b["id"])
    meta.append(metadata(entry))
    payload.extend(b"\x0a\x00" + network(10, entry))

items = read("items.json")["items"]
required = {}
tags = {}
for item in sorted(items, key=lambda i: i["name"]):
    name = item["name"]
    required[name] = dict(component_based=item["component_based"], runtime_id=item["id"], version=item["version"])
    if item.get("components"):
        compound = nbtlib.parse_nbt(item["components"])
        if not isinstance(compound, nbtlib.Compound):
            raise ValueError(f"Invalid component root for {name}")
        buffer = io.BytesIO()
        nbtlib.File({"components": compound}).write(buffer, byteorder="little")
        required[name]["component_nbt"] = base64.b64encode(buffer.getvalue()).decode("ascii")
    for tag in item.get("tags", []):
        tags.setdefault(tag, []).append(name)
if len(required) != 2109 or len(set(i["id"] for i in items)) != len(items):
    raise ValueError("Invalid item registry")
emit("canonical_block_states", bytes(payload))
emit("block_network_ids", ids)
emit("block_state_meta_map", meta)
emit("required_item_list", required)
emit("item_runtime_ids", {name: i["runtime_id"] for name, i in required.items()})
emit("item_tags", dict(sorted(tags.items())))
emit("voxel_shapes", read("voxel_shapes.json"))
emit("jigsaw_structure_data", read("jigsaw_structure_data.json"))
