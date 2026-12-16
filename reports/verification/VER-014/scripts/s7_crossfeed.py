"""Does normalization fully explain HF vs SP differences? For all 64,768 encodings:
 (a) HF unigram model (HF pre-tokenizer + model, HF normalizer bypassed) on SP's normalized string == SP ids?
 (b) SP segmenter with normalization disabled (in-memory proto: identity normalizer) on HF's normalized string == HF ids?"""
import sys, collections
sys.path.insert(0, sys.argv[1])
from v_common import *
import sentencepiece as spm
from sentencepiece import sentencepiece_model_pb2 as pb
t = load_hf(True); sp = load_sp(); bt = t.backend_tokenizer; N = bt.normalizer; PT = bt.pre_tokenizer; M = bt.model
mp = pb.ModelProto(); mp.ParseFromString((SNAP/"spiece.model").read_bytes())
mp.normalizer_spec.name = "identity"; mp.normalizer_spec.precompiled_charsmap = b""
# keep add_dummy_prefix / remove_extra_whitespaces / escape_whitespaces as in the model
spid = spm.SentencePieceProcessor(); spid.LoadFromSerializedProto(mp.SerializeToString())
print("identity SP sanity: Normalize('a  b') ->", repr(spid.Normalize(" a  B ")), " model SP ->", repr(sp.Normalize(" a  B ")))
def hf_model_ids(ns):
    words = [w for w, _ in PT.pre_tokenize_str(ns)]
    return [tok.id for w in words for tok in M.tokenize(w)]
a_bad = collections.Counter(); b_bad = collections.Counter(); n = 0; ex = []
for v in VARIANTS:
    for l in LANGS:
        for i, s in enumerate(build(v, l)):
            n += 1
            hf = t(s, add_special_tokens=False)["input_ids"]
            spi = sp.EncodeAsIds(s.lower())
            if hf_model_ids(sp.Normalize(s.lower())) != spi: a_bad[(v, l)] += 1
            hfn = N.normalize_str(s)
            r = spid.EncodeAsIds(hfn)
            if r != hf:
                b_bad[(v, l)] += 1
                if len(ex) < 5: ex.append((v, l, i+1, t.convert_ids_to_tokens(hf)[:12], spid.IdToPiece(r[:12]) if False else [spid.IdToPiece(x) for x in r[:12]]))
print("encodings:", n)
print("(a) HF model on SP-normalized != SP ids:", dict(a_bad))
print("(b) identity-SP on HF-normalized != HF ids:", dict(b_bad))
for e in ex: print("  example", e)
