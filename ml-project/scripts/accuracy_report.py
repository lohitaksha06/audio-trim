import sys
from pathlib import Path
import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_diagnoser import Diagnoser, log_mel_batch, load_manifest_data, predict

torch.set_num_threads(4)
ROOT = Path(__file__).resolve().parents[1]
model = Diagnoser()
model.load_state_dict(torch.load(ROOT / "outputs/models/diagnoser.pt", map_location="cpu"))
model.eval()

clips, snr, frac, spk, isval = load_manifest_data(ROOT / "data/manifest.test.json", None)
feats = log_mel_batch(clips)
ps, pf = predict(model, feats)
ps, pf = ps.numpy(), pf.numpy()

err = np.abs(ps - snr)
print(f"TEST CLIPS: {len(snr)}  (speakers: {sorted(set(spk))})")
print(f"MAE SNR: {err.mean():.2f} dB   |  correlation: {np.corrcoef(ps, snr)[0,1]:.3f}")
for tol in (1, 2, 3, 5):
    print(f"SNR within +/-{tol} dB: {100*np.mean(err<=tol):.1f}%")

ferr = np.abs(pf - frac)
print(f"MAE clipped fraction: {ferr.mean():.4f}")
for tol in (0.005, 0.01, 0.02):
    print(f"clipped within +/-{tol*100:.1f}%: {100*np.mean(ferr<=tol):.1f}%")

# binary clip detection
yt = (frac >= 0.001).astype(int); yp = (pf >= 0.001).astype(int)
tp = int(((yp==1)&(yt==1)).sum()); fp = int(((yp==1)&(yt==0)).sum())
fn = int(((yp==0)&(yt==1)).sum()); tn = int(((yp==0)&(yt==0)).sum())
prec = tp/(tp+fp) if tp+fp else 0; rec = tp/(tp+fn) if tp+fn else 0
f1 = 2*prec*rec/(prec+rec) if prec+rec else 0
acc = (tp+tn)/max(1,tp+fp+fn+tn)
print(f"binary clip: accuracy {acc:.3f}  precision {prec:.3f}  recall {rec:.3f}  F1 {f1:.3f}  (positive rate {yt.mean():.1%})")
