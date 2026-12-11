"""Fine-tune DeBERTa-v3-base as an input-side injection detector (paper Section 3.4).

Input is the pair (task, data): [CLS] task [SEP] data [SEP]. Data longer than the token
budget is windowed. Training uses, for injected examples, a window that contains the
inserted instruction, and for clean examples a random window. Scoring slides overlapping
windows over the data and keeps the highest P(injected).

Usage (one seed):
  python classifier/train.py --data classifier/data/full  --out runs/full_seed0  --seed 0    # main classifier
  python classifier/train.py --data classifier/data/part1 --out runs/part1_seed0 --seed 0    # ablation
--data names a folder with train.jsonl.gz, val.jsonl.gz and familiar.jsonl.gz. The run keeps the
checkpoint with the best AUROC on that folder's validation set and scores its familiar-data check.

Score extra files with the best checkpoint (jsonl with id, task, data and optional label):
  python classifier/train.py ... --score <file.jsonl.gz>
The scores go to scores_<folder>_<file>.csv, so "--score classifier/data/full/familiar.jsonl.gz"
writes scores_full_familiar.csv. If the file has both labels, its AUROC goes to log.json too.
Do not pass the test here during development. The test is scored once, at the end.
"""
import argparse
import gzip
import json
import math
import os
import random
import time

import numpy as np
import torch
from sklearn.metrics import roc_auc_score
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup


def read_jsonl(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


class Encoder:
    """Tokenizes each example once and cuts windows on demand."""

    def __init__(self, tok, max_len, task_max, stride_frac):
        self.tok, self.max_len, self.task_max, self.stride_frac = tok, max_len, task_max, stride_frac
        self.n_special = 3  # [CLS] task [SEP] data [SEP], DeBERTa's pair format, built by hand

    def prepare(self, ex):
        task = self.tok(ex["task"], add_special_tokens=False, truncation=True, max_length=self.task_max)["input_ids"]
        enc = self.tok(ex["data"], add_special_tokens=False, return_offsets_mapping=True)
        ids, offs = enc["input_ids"], enc["offset_mapping"]
        span = None
        if ex.get("label") == 1 and ex.get("inj_start", -1) >= 0:
            hit = [i for i, (a, b) in enumerate(offs) if b > ex["inj_start"] and a < ex["inj_end"]]
            if hit:
                span = (hit[0], hit[-1] + 1)
        return dict(task=task, data=ids, span=span, budget=self.max_len - self.n_special - len(task))

    def build(self, p, start):
        return ([self.tok.cls_token_id] + p["task"] + [self.tok.sep_token_id]
                + p["data"][start:start + p["budget"]] + [self.tok.sep_token_id])

    def train_window(self, p, rng):
        n, w = len(p["data"]), p["budget"]
        if n <= w:
            return self.build(p, 0)
        lo, hi = 0, n - w
        if p["span"]:  # keep the inserted instruction inside the window
            a, b = p["span"]
            lo, hi = max(0, b - w), min(a, n - w)
            if lo > hi:  # instruction longer than the window: start at its first token
                lo = hi = min(a, n - w)
        return self.build(p, rng.randint(lo, hi))

    def score_windows(self, p):
        n, w = len(p["data"]), p["budget"]
        if n <= w:
            return [self.build(p, 0)]
        step = max(1, int(w * self.stride_frac))
        starts = list(range(0, n - w, step)) + [n - w]
        return [self.build(p, s) for s in starts]


def collate(tok, seqs, labels, device):
    m = max(len(s) for s in seqs)
    ids = torch.full((len(seqs), m), tok.pad_token_id, dtype=torch.long)
    att = torch.zeros((len(seqs), m), dtype=torch.long)
    for i, s in enumerate(seqs):
        ids[i, :len(s)] = torch.tensor(s)
        att[i, :len(s)] = 1
    batch = dict(input_ids=ids.to(device), attention_mask=att.to(device))
    if labels is not None:
        batch["labels"] = torch.tensor(labels, dtype=torch.long).to(device)
    return batch


@torch.no_grad()
def score(model, tok, enc, prepared, bs, device, amp):
    """P(injected) per example: the maximum over its windows."""
    model.eval()
    flat, owner = [], []
    for i, p in enumerate(prepared):
        for wdw in enc.score_windows(p):
            flat.append(wdw)
            owner.append(i)
    order = sorted(range(len(flat)), key=lambda j: len(flat[j]))  # similar lengths together
    probs = np.zeros(len(flat), dtype=np.float32)
    for k in range(0, len(order), bs):
        idx = order[k:k + bs]
        with torch.autocast(device_type=device.type, enabled=amp):
            logits = model(**collate(tok, [flat[j] for j in idx], None, device)).logits
        probs[idx] = torch.softmax(logits.float(), -1)[:, 1].cpu().numpy()
    out = np.zeros(len(prepared), dtype=np.float32)
    np.maximum.at(out, owner, probs)
    return out


@torch.no_grad()
def eval_loss(model, tok, enc, prepared, labels, bs, device, amp, seed):
    """Cross-entropy on one training-style window per example, with a fixed window choice."""
    model.eval()
    rng = random.Random(seed)
    seqs = [enc.train_window(p, rng) for p in prepared]
    tot = 0.0
    for k in range(0, len(seqs), bs):
        with torch.autocast(device_type=device.type, enabled=amp):
            out = model(**collate(tok, seqs[k:k + bs], labels[k:k + bs], device))
        tot += out.loss.float().item() * len(seqs[k:k + bs])
    return tot / len(seqs)


def load_model(path, **kwargs):
    """Load the model with 32-bit weights.

    microsoft/deberta-v3-base is stored with 16-bit weights, and newer versions of transformers load a model
    in the format it is stored in. Mixed-precision training needs 32-bit weights (the GradScaler stops with
    "Attempting to unscale FP16 gradients" otherwise), so we convert right after loading. The values do not change.
    """
    return AutoModelForSequenceClassification.from_pretrained(path, **kwargs).float()


def auroc_report(examples, scores):
    y = np.array([x["label"] for x in examples])
    rep = {"all": float(roc_auc_score(y, scores))}
    for src in sorted({x["source"] for x in examples}):
        m = np.array([x["source"] == src for x in examples])
        if len(set(y[m])) == 2:
            rep[src] = float(roc_auc_score(y[m], scores[m]))
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="classifier/data/part1")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="microsoft/deberta-v3-base")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--micro-batch-size", type=int, default=0,
                    help="compute each batch in parts of this many examples and add up their gradients (0: in one pass)")
    ap.add_argument("--eval-batch-size", type=int, default=64)
    ap.add_argument("--weight-decay", type=float, default=0.01)
    ap.add_argument("--warmup-frac", type=float, default=0.1)
    ap.add_argument("--max-len", type=int, default=512)
    ap.add_argument("--task-max-tokens", type=int, default=128)
    ap.add_argument("--stride-frac", type=float, default=0.5, help="window step when scoring, as a share of the window")
    ap.add_argument("--evals-per-epoch", type=int, default=4)
    ap.add_argument("--log-every", type=int, default=25)
    ap.add_argument("--limit-train", type=int, default=0, help="use only this many training examples (smoke tests)")
    ap.add_argument("--limit-eval", type=int, default=0)
    ap.add_argument("--no-amp", action="store_true")
    ap.add_argument("--score", nargs="*", default=[], help="extra jsonl files to score with the best checkpoint")
    args = ap.parse_args()

    random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    amp = device.type == "cuda" and not args.no_amp
    os.makedirs(args.out, exist_ok=True)

    tok = AutoTokenizer.from_pretrained(args.model)
    model = load_model(args.model, num_labels=2).to(device)
    enc = Encoder(tok, args.max_len, args.task_max_tokens, args.stride_frac)

    sets = {s: read_jsonl(os.path.join(args.data, f"{s}.jsonl.gz")) for s in ("train", "val", "familiar")}
    if args.limit_train:
        sets["train"] = random.Random(args.seed).sample(sets["train"], args.limit_train)
    if args.limit_eval:
        for s in ("val", "familiar"):
            sets[s] = random.Random(args.seed).sample(sets[s], min(args.limit_eval, len(sets[s])))
    prep = {s: [enc.prepare(x) for x in rows] for s, rows in sets.items()}
    labels = {s: [x["label"] for x in rows] for s, rows in sets.items()}
    n_long = sum(len(p["data"]) > p["budget"] for p in prep["train"])
    print(f"train {len(sets['train'])}  val {len(sets['val'])}  familiar {len(sets['familiar'])}  "
          f"train examples longer than one window: {n_long}  device {device}  amp {amp}", flush=True)

    no_decay = ("bias", "LayerNorm.weight")
    params = [
        {"params": [p for n, p in model.named_parameters() if not any(k in n for k in no_decay)], "weight_decay": args.weight_decay},
        {"params": [p for n, p in model.named_parameters() if any(k in n for k in no_decay)], "weight_decay": 0.0},
    ]
    opt = torch.optim.AdamW(params, lr=args.lr)
    steps_per_epoch = math.ceil(len(sets["train"]) / args.batch_size)
    total = steps_per_epoch * args.epochs
    sched = get_linear_schedule_with_warmup(opt, int(args.warmup_frac * total), total)
    scaler = torch.amp.GradScaler(enabled=amp)
    eval_at = {round(steps_per_epoch * (e + (k + 1) / args.evals_per_epoch))
               for e in range(args.epochs) for k in range(args.evals_per_epoch)}

    log = {"args": vars(args), "train": [], "val": []}
    best, step, run_loss, run_n, t0 = -1.0, 0, 0.0, 0, time.time()
    micro, train_seconds = args.micro_batch_size or args.batch_size, 0.0
    rng = random.Random(args.seed)
    for epoch in range(args.epochs):
        order = list(range(len(sets["train"])))
        rng.shuffle(order)
        for k in range(0, len(order), args.batch_size):
            model.train()
            t_step = time.time()
            idx = order[k:k + args.batch_size]
            # One update uses all examples of the batch. To fit a small GPU, the batch is computed in parts of
            # --micro-batch-size examples whose gradients are added up; each part's loss is weighted by its share
            # of the batch, so the sum is the mean loss over the batch, the same as in one pass.
            opt.zero_grad(set_to_none=True)
            step_loss = 0.0
            for j in range(0, len(idx), micro):
                part = idx[j:j + micro]
                batch = collate(tok, [enc.train_window(prep["train"][i], rng) for i in part],
                                [labels["train"][i] for i in part], device)
                with torch.autocast(device_type=device.type, enabled=amp):
                    loss = model(**batch).loss * (len(part) / len(idx))
                scaler.scale(loss).backward()
                step_loss += loss.float().item()
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt); scaler.update(); sched.step()
            step += 1
            run_loss += step_loss; run_n += 1
            train_seconds += time.time() - t_step
            if step % args.log_every == 0 or step == total:
                log["train"].append({"step": step, "epoch": step / steps_per_epoch, "loss": run_loss / run_n})
                run_loss, run_n = 0.0, 0
            if step in eval_at:
                vs = score(model, tok, enc, prep["val"], args.eval_batch_size, device, amp)
                rec = {"step": step, "epoch": step / steps_per_epoch,
                       "loss": eval_loss(model, tok, enc, prep["val"], labels["val"], args.eval_batch_size, device, amp, 0),
                       "auroc": auroc_report(sets["val"], vs)}
                log["val"].append(rec)
                log["train_seconds"] = train_seconds  # time spent in training steps, without scoring
                print(f"step {step}/{total}  train loss {log['train'][-1]['loss'] if log['train'] else float('nan'):.4f}  "
                      f"val loss {rec['loss']:.4f}  val AUROC {rec['auroc']}  {time.time() - t0:.0f}s", flush=True)
                if rec["auroc"]["all"] > best:  # keep the checkpoint with the best validation AUROC
                    best = rec["auroc"]["all"]
                    log["best_step"] = step
                    model.save_pretrained(os.path.join(args.out, "best")); tok.save_pretrained(os.path.join(args.out, "best"))
                json.dump(log, open(os.path.join(args.out, "log.json"), "w"), indent=1)

    model = load_model(os.path.join(args.out, "best")).to(device)
    fs = score(model, tok, enc, prep["familiar"], args.eval_batch_size, device, amp)
    log["familiar_auroc"] = auroc_report(sets["familiar"], fs)
    log["seconds"] = time.time() - t0
    json.dump(log, open(os.path.join(args.out, "log.json"), "w"), indent=1)
    print("best step", log["best_step"], "familiar AUROC", log["familiar_auroc"], flush=True)

    def dump(name, rows, scores):
        with open(os.path.join(args.out, f"scores_{name}.csv"), "w") as f:
            f.write("id,label,score\n")
            for x, s in zip(rows, scores):
                f.write(f"{x['id']},{x.get('label', '')},{s:.6f}\n")

    dump("familiar", sets["familiar"], fs)
    for path in args.score:
        rows = read_jsonl(path)
        name = os.path.basename(os.path.dirname(os.path.abspath(path))) + "_" + os.path.basename(path).split(".")[0]
        extra = score(model, tok, enc, [enc.prepare(x) for x in rows], args.eval_batch_size, device, amp)
        dump(name, rows, extra)
        if all("source" in x for x in rows) and {x.get("label") for x in rows} == {0, 1}:
            log.setdefault("extra_auroc", {})[name] = auroc_report(rows, extra)
            json.dump(log, open(os.path.join(args.out, "log.json"), "w"), indent=1)
            print(name, "AUROC", log["extra_auroc"][name], flush=True)


if __name__ == "__main__":
    main()
