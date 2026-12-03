"""Extract the dataset and NILM training artifacts and install the House 2 model.

- dataset/archive.zip            -> dataset/ (REFIT CSVs); the REFIT seed revision reads
                                    dataset/CLEAN_House2.csv (mounted at /data in the api container)
- dataset/training/artifacts.zip -> dataset/training/artifacts/
                                      nilm_pipeline.pt2   architecture + weights (torch.export)
                                      nilm_pipeline.pt    weights + config
                                                          (torch.load weights_only=True)
                                      nilm_pipeline.json  metadata (appliances, thresholds, I/O
                                                          spec, test results)
                                      inference.py, model/  architecture source +
                                                            NILMModel.predict
                                    dataset/training/data/refit_house2_windows{,_L256,_L512}.npz
"""

import shutil
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
ARCHIVES = [ROOT / "dataset" / "archive.zip", ROOT / "dataset" / "training" / "artifacts.zip"]

if __name__ == "__main__":
    missing = [a for a in ARCHIVES if not a.exists()]
    if missing:
        raise FileNotFoundError(f"Archive(s) not found: {', '.join(map(str, missing))}")
    for archive_path in ARCHIVES:
        with ZipFile(archive_path) as archive:
            archive.extractall(ROOT)  # members are stored with repo-relative paths
        print(f"Extracted {archive_path.relative_to(ROOT)}")
    # The House 2 demo home and the shared model: dataset/models/ is not in git.
    house2 = ROOT / "dataset" / "models" / "nilm" / "house2"
    house2.mkdir(parents=True, exist_ok=True)
    for name in ("nilm_pipeline.pt", "nilm_pipeline.json"):
        if not (house2 / name).exists():  # never replace a bundle trained on this machine
            shutil.copy(ROOT / "dataset" / "training" / "artifacts" / name, house2 / name)
