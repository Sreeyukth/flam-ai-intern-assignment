import sys, json
sys.path.insert(0, sys.argv[1])
from v_common import *
for ka in (True, None):
    t = load_hf(ka)
    print("=== keep_accents arg:", ka, type(t).__name__, "is_fast", t.is_fast, "do_lower_case", getattr(t, "do_lower_case", "?"), "keep_accents", getattr(t, "keep_accents", "?"))
    bt = t.backend_tokenizer
    j = json.loads(bt.to_str())
    norm = j["normalizer"]
    def short(n):
        if n is None: return None
        if n.get("type") == "Sequence": return [short(x) for x in n["normalizers"]]
        d = dict(n)
        if "precompiled_charsmap" in d: d["precompiled_charsmap"] = f"<{len(d['precompiled_charsmap'])} b64 chars>"
        return d
    print("normalizer:", json.dumps(short(norm), ensure_ascii=False))
    print("pre_tokenizer:", json.dumps(j["pre_tokenizer"], ensure_ascii=False))
    print("post_processor:", json.dumps(j["post_processor"], ensure_ascii=False)[:400])
    print("decoder:", json.dumps(j["decoder"], ensure_ascii=False))
    m = j["model"]; print("model type", m["type"], "unk_id", m.get("unk_id"), "byte_fallback", m.get("byte_fallback"), "vocab", len(m["vocab"]))
    print("special ids", t.cls_token, t.cls_token_id, t.sep_token, t.sep_token_id, t.unk_token, t.unk_token_id, "model_max_length", t.model_max_length)
    e = t("hello world"); print("with specials:", t.convert_ids_to_tokens(e["input_ids"]))
sp = load_sp()
print("SP vocab", sp.GetPieceSize(), "unk", sp.unk_id(), "bos", sp.bos_id(), "eos", sp.eos_id())
from sentencepiece import sentencepiece_model_pb2 as pb
mp = pb.ModelProto(); mp.ParseFromString((SNAP/"spiece.model").read_bytes())
ns = mp.normalizer_spec
print("SP normalizer_spec name:", ns.name, "add_dummy_prefix", ns.add_dummy_prefix, "remove_extra_whitespaces", ns.remove_extra_whitespaces, "escape_whitespaces", ns.escape_whitespaces, "charsmap bytes", len(ns.precompiled_charsmap))
print("denormalizer:", mp.denormalizer_spec.name, len(mp.denormalizer_spec.precompiled_charsmap))
ts = mp.trainer_spec
print("trainer: model_type", ts.model_type, "vocab", ts.vocab_size, "split_by_whitespace", ts.split_by_whitespace, "byte_fallback", ts.byte_fallback, "treat_ws_as_suffix", ts.treat_whitespace_as_suffix, "split_digits", ts.split_digits, "control", ts.control_symbols, "user", list(ts.user_defined_symbols)[:10])
