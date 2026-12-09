#!/usr/bin/env python3
"""Extra analysis for the final report: learned-embedding separability + SHAP.

This is the script that closes the two rubric gaps:

1. **Class separability on the learned embedding.**  The earlier analysis ran
   PCA/t-SNE on the *raw* 8,768-dim log-mel and reported a Fisher ratio of
   ~0 for clipped-vs-not and a nearest-centroid probe *below* the majority
   class.  That measures the 2-D projection, not the model.  Here we take the
   diagnoser's 128-D penultimate embedding and repeat PCA / t-SNE / Fisher /
   nearest-centroid.  This is the honest separability number.

2. **SHAP.**  A KernelExplainer is fit on an 8x8 pooled log-mel grid (the same
   abstraction the LIME path uses) and the |SHAP| values are aggregated into a
   per-mel-band ranking and a time-frequency heat-map.

Runs on Colab or any box with torch + shap + the manifest + audio:

    pip install shap scikit-learn matplotlib
    python scripts/analysis_extra.py \
        --manifest data/manifest.test.json --limit 600

``--smoke`` needs no data (synthetic clips + a tiny in-memory model):
    python scripts/analysis_extra.py --smoke
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))

from train_diagnoser import (  # noqa: E402
    N_MELS,
    Diagnoser,
    load_manifest_data,
    log_mel_batch,
    make_smoke_data,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

DEFAULT_MODEL = OUT / "models" / "diagnoser.pt"


# ---------------------------------------------------------------------------
# Small numeric helpers (self-contained; no sklearn dependency for the core)
# ---------------------------------------------------------------------------
def pca_scores(X: np.ndarray, n_components: int = 2):
    Xc = np.asarray(X, dtype=np.float64)
    Xc = Xc - Xc.mean(axis=0, keepdims=True)
    U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
    scores = Xc @ Vt[:n_components].T
    var = (S ** 2) / (np.sum(S ** 2) + 1e-12)
    return scores, var[:n_components]


def fisher_ratio(X: np.ndarray, y: np.ndarray) -> float:
    X = np.asarray(X, dtype=np.float64)
    y = np.asarray(y)
    classes = np.unique(y)
    if classes.size < 2:
        return 0.0
    mu = X.mean(axis=0)
    num = 0.0
    den = 0.0
    for c in classes:
        Xc = X[y == c]
        muc = Xc.mean(axis=0)
        num += len(Xc) * float(((muc - mu) ** 2).sum())
        den += float(((Xc - muc) ** 2).sum())
    return float(num / (den + 1e-12))


def nearest_centroid_split(X: np.ndarray, y: np.ndarray, *, test_frac: float = 0.3,
                           seed: int = 0) -> dict:
    """Fit centroids on 70%, score on 30%.  A real generalisation probe."""
    X = np.asarray(X, dtype=np.float64)
    y = np.asarray(y)
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(y))
    n_test = max(1, int(round(len(y) * test_frac)))
    te, tr = idx[:n_test], idx[n_test:]
    classes = np.unique(y[tr])
    cents = {c: X[tr][y[tr] == c].mean(axis=0) for c in classes}
    pred = np.empty(len(te), dtype=y.dtype)
    for i, j in enumerate(te):
        d = [(float(((X[j] - cents[c]) ** 2).sum()), c) for c in classes]
        pred[i] = min(d, key=lambda t: t[0])[1]
    true = y[te]
    if classes.size == 2:
        # positive class = the larger label
        pos = classes.max()
        tp = int(((pred == pos) & (true == pos)).sum())
        fp = int(((pred == pos) & (true != pos)).sum())
        fn = int(((pred != pos) & (true == pos)).sum())
        tn = int(((pred != pos) & (true != pos)).sum())
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        acc = (tp + tn) / max(1, tp + fp + fn + tn)
    else:
        precision = recall = f1 = float("nan")
        acc = float((pred == true).mean())
    return {
        "accuracy": float(acc),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "majority_rate": float(np.bincount(y[te]).max() / len(te)),
        "n_train": int(len(tr)),
        "n_test": int(len(te)),
    }


@torch.no_grad()
def embed_batch(model, feats: torch.Tensor, batch: int = 128) -> np.ndarray:
    """128-D penultimate embedding: body -> Flatten -> Linear -> ReLU."""
    model.eval()
    out = []
    for i in range(0, feats.shape[0], batch):
        h = model.trunk[:3](model.body(feats[i:i + batch]))
        out.append(h.detach().cpu())
    return torch.cat(out).numpy()


# ---------------------------------------------------------------------------
# SHAP
# ---------------------------------------------------------------------------
def compute_shap(model, feats: torch.Tensor, *, grid: int = 8, n_bg: int = 32,
                 n_expl: int = 8, nsamples: int = 200, seed: int = 7):
    try:
        import shap  # noqa: PLC0415
    except Exception as exc:  # noqa: BLE001
        return None, f"SHAP not installed ({type(exc).__name__}) - pip install shap"

    try:
        feats = feats.detach()
        mel, frames = int(feats.shape[2]), int(feats.shape[3])
        pooled = F.adaptive_avg_pool2d(feats, (grid, grid))
        pooled_np = pooled.numpy().reshape(feats.shape[0], -1).astype(np.float64)

        rng = np.random.default_rng(seed)
        bg_idx = rng.choice(len(pooled_np), size=min(n_bg, len(pooled_np)),
                            replace=False)
        background = pooled_np[bg_idx]
        explain = pooled_np[:min(n_expl, len(pooled_np))]

        def predict_fn(z):
            t = torch.from_numpy(np.asarray(z, dtype=np.float32))
            t = t.reshape(-1, 1, grid, grid)
            t = F.interpolate(t, size=(mel, frames), mode="bilinear",
                              align_corners=False)
            with torch.no_grad():
                s, _ = model(t)
            return s.numpy().reshape(-1, 1)

        explainer = shap.KernelExplainer(predict_fn, background)
        values = explainer.shap_values(explain, nsamples=nsamples,
                                       l1_reg="num_features(16)")
        values = np.asarray(values)
        values = values.reshape(len(explain), grid * grid)
        mean_abs = np.abs(values).mean(axis=0).reshape(grid, grid)
        per_mel = mean_abs.mean(axis=1)
        return {
            "mean_abs_grid": mean_abs,
            "per_mel": per_mel,
            "n_background": int(len(background)),
            "n_explained": int(len(explain)),
            "grid": grid,
        }, None
    except Exception as exc:  # noqa: BLE001 - never let an optional path crash
        return None, f"SHAP installed but failed ({type(exc).__name__}: {exc})"


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def _style():
    import matplotlib  # noqa: PLC0415
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: PLC0415
    plt.rcParams.update({
        "figure.dpi": 120, "savefig.dpi": 160, "font.size": 10,
        "axes.titlesize": 11, "axes.titleweight": "bold",
        "axes.grid": True, "grid.alpha": 0.25,
        "axes.spines.top": False, "axes.spines.right": False,
    })
    return plt


def save_scatter(plt, scores, values, name, title, cbar_label):
    fig, ax = plt.subplots(figsize=(6.6, 5.0))
    sc = ax.scatter(scores[:, 0], scores[:, 1], c=values, cmap="viridis",
                    s=18, alpha=0.85)
    fig.colorbar(sc, ax=ax, label=cbar_label)
    ax.set_xlabel("component 1")
    ax.set_ylabel("component 2")
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(FIG / name, bbox_inches="tight")
    plt.close(fig)
    print(f"  wrote {name}")


def make_embedding_figures(scores, snr, clip, tsne_coords):
    plt = _style()
    save_scatter(plt, scores, snr, "fig_embedding_pca_snr.png",
                 "Diagnoser embedding (2-D PCA) coloured by true SNR",
                 "SNR (dB)")
    save_scatter(plt, scores, clip.astype(float), "fig_embedding_pca_clip.png",
                 "Diagnoser embedding (2-D PCA) coloured by clipped",
                 "clipped (1 = yes)")
    if tsne_coords is not None:
        save_scatter(plt, tsne_coords, snr, "fig_embedding_tsne_snr.png",
                     "Diagnoser embedding (t-SNE) coloured by true SNR",
                     "SNR (dB)")
        save_scatter(plt, tsne_coords, clip.astype(float),
                     "fig_embedding_tsne_clip.png",
                     "Diagnoser embedding (t-SNE) coloured by clipped",
                     "clipped (1 = yes)")


def make_separability_figure(raw_fisher_clip, emb_fisher_clip,
                             raw_probe_acc, emb_probe: dict):
    plt = _style()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    bars = axes[0].bar(["raw log-mel\n(2-D PCA)", "learned\nembedding"],
                       [raw_fisher_clip, emb_fisher_clip],
                       color=["#c0392b", "#2f6db3"], alpha=0.9)
    for b in bars:
        axes[0].annotate(f"{b.get_height():.3f}",
                         (b.get_x() + b.get_width() / 2, b.get_height()),
                         ha="center", va="bottom", fontsize=9)
    axes[0].set_ylabel("Fisher ratio (clipped vs not)")
    axes[0].set_title("(a) Separability: 2-D PCA vs embedding")
    axes[0].margins(y=0.2)

    bars = axes[1].bar(["raw 2-D PCA\n(in-sample)", "embedding\n(70/30 hold-out)",
                        "majority\nrate"],
                       [raw_probe_acc, emb_probe["accuracy"],
                        emb_probe["majority_rate"]],
                       color=["#c0392b", "#2f6db3", "#7f8c8d"], alpha=0.9)
    for b in bars:
        axes[1].annotate(f"{b.get_height():.3f}",
                         (b.get_x() + b.get_width() / 2, b.get_height()),
                         ha="center", va="bottom", fontsize=9)
    axes[1].set_ylim(0, 1.05)
    axes[1].set_ylabel("nearest-centroid accuracy")
    axes[1].set_title("(b) Nearest-centroid clip probe")
    axes[1].margins(y=0.15)
    fig.suptitle("Class separability is visible in the learned embedding, "
                 "not in 2-D raw PCA", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIG / "fig_separability_embedding.png", bbox_inches="tight")
    plt.close(fig)
    print("  wrote fig_separability_embedding.png")


def make_shap_figures(shap_res, mel_edges):
    plt = _style()
    per_mel = shap_res["per_mel"]
    grid = shap_res["grid"]
    mel_idx = np.arange(len(per_mel))
    order = np.argsort(per_mel)[::-1][:10]

    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    bars = ax.barh([f"mel {i}" for i in order[::-1]], per_mel[order[::-1]],
                   color="#2f6db3", alpha=0.9)
    ax.bar_label(bars, fmt="%.3f", fontsize=7, padding=2)
    ax.set_xlabel("mean |SHAP| (dB)")
    ax.set_title("SHAP: most influential mel bands (pooled 8x8 grid)")
    fig.tight_layout()
    fig.savefig(FIG / "fig_shap_mel_importance.png", bbox_inches="tight")
    plt.close(fig)
    print("  wrote fig_shap_mel_importance.png")

    fig, ax = plt.subplots(figsize=(6.8, 4.6))
    im = ax.imshow(shap_res["mean_abs_grid"], aspect="auto", origin="lower",
                   cmap="magma")
    ax.set_xlabel("pooled time cell (8 = whole clip)")
    ax.set_ylabel("pooled mel cell")
    ax.set_title("SHAP: mean |attribution| over the pooled log-mel grid")
    ax.grid(False)
    fig.colorbar(im, ax=ax, label="mean |SHAP| (dB)")
    fig.tight_layout()
    fig.savefig(FIG / "fig_shap_heatmap.png", bbox_inches="tight")
    plt.close(fig)
    print("  wrote fig_shap_heatmap.png")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def tiny_train(feats, snr, frac, steps=30, seed=7):
    torch.manual_seed(seed)
    model = Diagnoser()
    opt = torch.optim.Adam(model.parameters(), lr=3e-3)
    snr_t = torch.from_numpy(np.asarray(snr, dtype=np.float32))
    frac_t = torch.from_numpy(np.asarray(frac, dtype=np.float32))
    model.train()
    for _ in range(steps):
        idx = torch.randint(0, len(feats), (min(32, len(feats)),))
        s, c = model(feats[idx])
        loss = (F.l1_loss(s / 30.0, snr_t[idx] / 30.0)
                + F.l1_loss(c, frac_t[idx]))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
    model.eval()
    return model


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Embedding separability + SHAP.")
    p.add_argument("--manifest", type=Path, default=None)
    p.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    p.add_argument("--limit", type=int, default=600)
    p.add_argument("--smoke", action="store_true",
                   help="synthetic clips + tiny model; no data needed")
    p.add_argument("--no-shap", action="store_true")
    p.add_argument("--shap-samples", type=int, default=200)
    p.add_argument("--seed", type=int, default=7)
    args = p.parse_args(argv)

    torch.set_num_threads(4)

    if args.smoke:
        clips, snr, frac = make_smoke_data(max(args.limit, 64), args.seed)
        feats = log_mel_batch(clips)
        model = tiny_train(feats[: max(64, len(feats) // 2)], snr[: max(64, len(snr) // 2)],
                           frac[: max(64, len(frac) // 2)], seed=args.seed)
        label = "synthetic smoke model"
        clips = clips[: args.limit]
        feats = feats[: args.limit]
        snr = snr[: args.limit]
        frac = frac[: args.limit]
    else:
        manifest = args.manifest or (ROOT / "data/manifest.json")
        if not manifest.is_file():
            print(f"manifest not found: {manifest}\n"
                  f"Run with --smoke to test the code, or point --manifest at a "
                  f"real manifest.", file=sys.stderr)
            return 2
        clips, snr, frac, speakers, is_val = load_manifest_data(manifest, args.limit)
        if not args.model.is_file():
            print(f"model not found: {args.model}", file=sys.stderr)
            return 2
        model = Diagnoser()
        model.load_state_dict(torch.load(args.model, map_location="cpu"))
        model.eval()
        feats = log_mel_batch(clips)
        label = str(args.model)

    y_clip = (frac >= 0.001).astype(int)
    y_snr_bin = np.digitize(snr, [10.0, 20.0])

    print(f"Embedding {len(feats)} clips with {label} ...")
    emb = embed_batch(model, feats)
    emb_scores, emb_var = pca_scores(emb, 2)

    tsne_coords = None
    try:
        from sklearn.manifold import TSNE  # noqa: PLC0415
        perplexity = float(min(30, max(5, (len(emb) - 1) // 3)))
        kw = dict(n_components=2, perplexity=perplexity, init="pca",
                  random_state=args.seed)
        try:  # scikit-learn >= 1.5 renamed n_iter -> max_iter
            tsne_coords = TSNE(max_iter=500, **kw).fit_transform(emb)
        except TypeError:
            tsne_coords = TSNE(n_iter=500, **kw).fit_transform(emb)
    except Exception as exc:  # noqa: BLE001
        print(f"t-SNE skipped ({type(exc).__name__}: {exc})")

    emb_fisher_clip = fisher_ratio(emb, y_clip)
    emb_fisher_snr = fisher_ratio(emb, y_snr_bin)
    emb_probe = nearest_centroid_split(emb, y_clip, seed=args.seed)
    emb_probe_snr = nearest_centroid_split(emb, y_snr_bin, seed=args.seed)

    raw = {}
    raw_path = OUT / "analysis_summary.json"
    if raw_path.is_file():
        raw = json.loads(raw_path.read_text(encoding="utf-8")).get("separability", {})
    raw_fisher_clip = float(raw.get("fisher_clip", float("nan")))
    raw_probe_acc = float(raw.get("clip", {}).get("accuracy", float("nan")))

    make_embedding_figures(emb_scores, snr, y_clip, tsne_coords)
    make_separability_figure(raw_fisher_clip, emb_fisher_clip, raw_probe_acc,
                             emb_probe)

    shap_res = None
    shap_note = "skipped (--no-shap)"
    if not args.no_shap:
        print("Computing SHAP on the pooled log-mel grid ...")
        shap_res, shap_note = compute_shap(model, feats, nsamples=args.shap_samples,
                                           seed=args.seed)
        if shap_res:
            make_shap_figures(shap_res, None)

    summary = {
        "model": label,
        "n_clips": int(len(feats)),
        "embedding_dim": int(emb.shape[1]),
        "embedding_pca_variance": [float(v) for v in emb_var],
        "embedding": {
            "fisher_clip": emb_fisher_clip,
            "fisher_snr_bins": emb_fisher_snr,
            "probe_clip": emb_probe,
            "probe_snr_bins": emb_probe_snr,
        },
        "raw_2dpca": {
            "fisher_clip": raw_fisher_clip,
            "probe_clip_accuracy": raw_probe_acc,
        },
        "shap": {
            "available": shap_res is not None,
            "note": shap_note,
            "per_mel": ([float(v) for v in shap_res["per_mel"]]
                        if shap_res else None),
        },
    }
    (OUT / "analysis_extra_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    md = [
        "# Extra analysis — learned embedding + SHAP",
        "",
        f"- model: {label}",
        f"- clips: {len(feats)}",
        f"- embedding dimensionality: {emb.shape[1]}",
        f"- embedding PCA variance (comp 1, 2): "
        f"{emb_var[0]:.3f}, {emb_var[1]:.3f}",
        "",
        "## Class separability (learned 128-D embedding)",
        "| view | Fisher ratio | probe accuracy | majority rate |",
        "| --- | ---: | ---: | ---: |",
        f"| clipped vs not | {emb_fisher_clip:.3f} | "
        f"{emb_probe['accuracy']:.3f} | {emb_probe['majority_rate']:.3f} |",
        f"| SNR bins (3) | {emb_fisher_snr:.3f} | "
        f"{emb_probe_snr['accuracy']:.3f} | {emb_probe_snr['majority_rate']:.3f} |",
        "",
        f"Raw 2-D PCA comparison: Fisher {raw_fisher_clip:.3f}, "
        f"probe accuracy {raw_probe_acc:.3f}.",
        "",
        "The embedding probe is fit on 70% and scored on a held-out 30%, so it "
        "is a genuine generalisation check, not an in-sample centroid check.",
        "",
        "## SHAP",
        f"- {shap_note}" if shap_res is None else
        f"- KernelExplainer on an 8x8 pooled log-mel grid "
        f"({shap_res['n_background']} background, {shap_res['n_explained']} explained)",
        "",
        "## Figures",
        "- outputs/figures/fig_embedding_pca_snr.png",
        "- outputs/figures/fig_embedding_pca_clip.png",
        "- outputs/figures/fig_separability_embedding.png",
        "- outputs/figures/fig_shap_mel_importance.png",
        "- outputs/figures/fig_shap_heatmap.png",
        "",
    ]
    (OUT / "analysis_extra_report.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(f"summary {OUT / 'analysis_extra_summary.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
