"""Wrapper: loads bars/levels/boxes (various shapes), calls generate_chart.

Usage:
  python _run_chart.py BARS LEVELS OUTPUT DAYS [TIMEFRAME] [BOXES] [HIDE_EXTENSIONS]

Each input file may be:
  - persisted MCP tool output: [{"type":"text","text":"{...}"}]
  - dict with "bars"/"zones"/"levels"/"labels" key
  - raw list
Pass "" for LEVELS or BOXES to skip.
HIDE_EXTENSIONS: "1" to hide Fibo levels > 100% (127.2%, 161.8%, 200%), default "0".
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from chart_generator import generate_chart


def load_json_or_empty(path_str):
    if not path_str:
        return None
    p = Path(path_str)
    if not p.exists():
        return None
    return json.loads(p.read_text())


def unwrap(raw, list_key):
    """Unwrap a payload to a list. list_key is a key (or comma-separated keys to try in order)
    holding the list, e.g. 'bars', 'zones', 'levels,labels'."""
    keys = [k.strip() for k in list_key.split(",")] if isinstance(list_key, str) else [list_key]

    def pick(d):
        for k in keys:
            if k in d:
                return d[k]
        return None

    if raw is None:
        return []
    if isinstance(raw, list) and raw and isinstance(raw[0], dict) and raw[0].get("type") == "text":
        inner = json.loads(raw[0]["text"])
        v = pick(inner)
        if v is not None:
            return v
        if "studies" in inner and inner["studies"]:
            v = pick(inner["studies"][0])
            if v is not None:
                return v
        return []
    if isinstance(raw, dict):
        v = pick(raw)
        if v is not None:
            return v
        if "studies" in raw and raw["studies"]:
            v = pick(raw["studies"][0])
            if v is not None:
                return v
        return []
    if isinstance(raw, list):
        return raw
    return []


BARS_FILE = sys.argv[1]
LEVELS_FILE = sys.argv[2]
OUTPUT = sys.argv[3]
DAYS = int(sys.argv[4])
TIMEFRAME = sys.argv[5] if len(sys.argv) > 5 else "M5"
BOXES_FILE = sys.argv[6] if len(sys.argv) > 6 else ""
HIDE_EXTENSIONS = sys.argv[7] == "1" if len(sys.argv) > 7 else False

bars_src = unwrap(load_json_or_empty(BARS_FILE), "bars")
bars = [
    {
        "ts": b.get("ts", b.get("time")),
        "open": b["open"],
        "high": b["high"],
        "low": b["low"],
        "close": b["close"],
        "volume": b.get("volume", 0),
    }
    for b in bars_src
]

levels_src = unwrap(load_json_or_empty(LEVELS_FILE), "levels,labels") if LEVELS_FILE else []
levels = [
    {"label": l.get("label", l.get("text", "")), "price": l["price"]}
    for l in levels_src
]

boxes_src = unwrap(load_json_or_empty(BOXES_FILE), "zones") if BOXES_FILE else []
boxes = [
    {"high": b.get("high", b.get("top")), "low": b.get("low", b.get("bottom"))}
    for b in boxes_src
]

generate_chart(
    json.dumps(bars),
    json.dumps(levels),
    OUTPUT,
    "",
    DAYS,
    json.dumps(boxes),
    TIMEFRAME,
    HIDE_EXTENSIONS,
)
