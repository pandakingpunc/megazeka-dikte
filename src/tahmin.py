"""Tahmin üretir (Colab/CUDA). Taban ya da adaptörle, ölçüm kümesindeki her girdi için düzeltilmiş metin yazar.

  python -X utf8 src/tahmin.py --model models/v1 --kume degerlendirme/kor1.jsonl --cikti reports/tahmin-v1-kor1.jsonl
  python -X utf8 src/tahmin.py --model unsloth/Qwen3.5-4B --kume ... --cikti reports/tahmin-taban-kor1.jsonl

Kümedeki not alanı sistem mesajına SABIT_YONERGE ile birlikte konur (sentetik test satırlarında mesajlar aynen kullanılır).
--ciplak: yönerge yok, yalnız not (varsa) / hiç sistem mesajı yok.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import mesajlar  # noqa: E402


def kume_oku(yol):
    for s in open(yol, encoding="utf-8"):
        if not s.strip():
            continue
        r = json.loads(s)
        if "messages" in r:
            m = [x for x in r["messages"] if x["role"] != "assistant"]
            yield (r.get("id") or r["meta"]["id"]), m
        else:
            yield r["id"], None, r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--kume", required=True)
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--max-yeni", type=int, default=768)
    ap.add_argument("--ciplak", action="store_true")
    a = ap.parse_args()

    import torch
    from unsloth import FastLanguageModel
    model, tok = FastLanguageModel.from_pretrained(a.model, max_seq_length=2048, load_in_4bit=True)
    tok = getattr(tok, "tokenizer", tok)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    FastLanguageModel.for_inference(model)

    isler = []
    for x in kume_oku(a.kume):
        if x[1] is not None:
            isler.append((x[0], x[1]))
        else:
            r = x[2]
            isler.append((r["id"], mesajlar(r["ham"], r.get("notlar"), yonerge=not a.ciplak)))
    bitti = set()
    if os.path.exists(a.cikti):
        bitti = {json.loads(s)["id"] for s in open(a.cikti, encoding="utf-8") if s.strip()}
    isler = [i for i in isler if i[0] not in bitti]
    print(f"{len(isler)} girdi ({len(bitti)} önceden bitmiş)", flush=True)
    t0 = time.time()
    with open(a.cikti, "a", encoding="utf-8") as f:
        for b in range(0, len(isler), a.batch):
            parti = isler[b:b + a.batch]
            metinler = [tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True, enable_thinking=False)
                        for _, m in parti]
            girdi = tok(metinler, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            with torch.no_grad():
                cikti = model.generate(**girdi, max_new_tokens=a.max_yeni, do_sample=False)
            for (iid, _), c in zip(parti, cikti):
                yazi = tok.decode(c[girdi["input_ids"].shape[1]:], skip_special_tokens=True).strip()
                f.write(json.dumps({"id": iid, "cikti": yazi}, ensure_ascii=False) + "\n")
            f.flush()
            print(f"{b + len(parti)}/{len(isler)} · {time.time() - t0:.0f} sn", flush=True)


if __name__ == "__main__":
    main()
