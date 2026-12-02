from pathlib import Path
import os
import sys
import tempfile
root = Path(__file__).resolve().parent
os.chdir(root)
sys.path.insert(0, str(root))
sys.pycache_prefix = tempfile.mkdtemp(prefix="hk_traffic_cache_")
if __name__ == "__main__":
    import app.scoring
    import app.score_report
    print("Scoring:", app.scoring.__file__, flush=True)
    print("Report:", app.score_report.__file__, flush=True)
    print("Version: http://127.0.0.1:8012/api/scoring/report-version", flush=True)
    print("Site: http://127.0.0.1:8012", flush=True)
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8012, reload=False)
