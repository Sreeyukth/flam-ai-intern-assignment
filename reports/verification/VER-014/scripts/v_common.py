"""VER-014 independent variant builder and tokenizer loaders (written blind to the A3 scripts)."""
import hashlib, json, re, unicodedata, os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5] / "submission/partA"  # [REPO]: repository root, from this file's location
CORPUS = ROOT / "data/flores200/raw"
SNAP = Path(os.path.expanduser("~/.cache/huggingface/hub/models--ai4bharat--indic-bert/snapshots/4842dd258ecc0546f0d660b76a3b22a9c632f401"))
LANGS = ["eng_Latn","hin_Deva","mar_Deva","ben_Beng","kan_Knda","tam_Taml","tel_Telu","mal_Mlym"]
REV = "4842dd258ecc0546f0d660b76a3b22a9c632f401"

# own RFC-4180 single-field recogniser: whole line is "...", inner has only "" pairs, at least one pair
_FIELD = re.compile(r'^"((?:[^"]|"")*)"$', re.S)

def _one_layer(s):
    m = _FIELD.match(s)
    if not m or '""' not in m.group(1):
        return None
    return m.group(1).replace('""', '"')

def my_csv_decode(s):
    for _ in range(2):
        d = _one_layer(s)
        if d is None:
            return s
        s = d
    assert _one_layer(s) is None, "deeper than 2"
    return s

def my_trim(s):
    return re.sub(r'^ +| +$', '', s)

def my_collapse(s):
    return re.sub(r' {2,}', ' ', s)

def my_nfc(s):
    return unicodedata.normalize("NFC", s)

def my_zwsp(s):
    return s.replace("​", "")

VARIANTS = {  # ops listed in fixed pipeline order csv -> nfc -> trim -> collapse -> zwsp
    "V0_raw": [],
    "P_primary": [my_csv_decode, my_nfc, my_trim],
    "S1_no_nfc": [my_csv_decode, my_trim],
    "S2_no_csv_decode": [my_nfc, my_trim],
    "S3_edges_kept": [my_csv_decode, my_nfc],
    "S4_spaces_collapsed": [my_csv_decode, my_nfc, my_trim, my_collapse],
    "S5_zwsp_removed": [my_csv_decode, my_nfc, my_trim, my_zwsp],
    "S6_serialized_untrimmed": [my_nfc],
}

def read_raw(lang):
    b = (CORPUS / f"{lang}.devtest").read_bytes()
    t = b.decode("utf-8")
    assert "\r" not in t and t.endswith("\n")
    lines = t[:-1].split("\n")
    assert len(lines) == 1012
    return lines

def build(variant, lang):
    out = []
    for s in read_raw(lang):
        for f in VARIANTS[variant]:
            s = f(s)
        out.append(s)
    return out

def sha(lines):
    return hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest()

def articles():
    rows = (CORPUS / "metadata_devtest.tsv").read_text(encoding="utf-8").rstrip("\n").split("\n")
    hdr = rows[0].split("\t"); i = hdr.index("URL")
    urls = [r.split("\t")[i] for r in rows[1:]]
    assert len(urls) == 1012
    return urls

def load_hf(keep_accents=True, **kw):
    from transformers import AutoTokenizer
    if keep_accents is None:
        return AutoTokenizer.from_pretrained("ai4bharat/indic-bert", revision=REV, **kw)
    return AutoTokenizer.from_pretrained("ai4bharat/indic-bert", revision=REV, keep_accents=keep_accents, **kw)

def load_sp():
    import sentencepiece as spm
    sp = spm.SentencePieceProcessor()
    sp.Load(str(SNAP / "spiece.model"))
    return sp
