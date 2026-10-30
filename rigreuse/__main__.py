"""python -m rigreuse              lacing analysis, writes results/
python -m rigreuse --yield        also run the sweep-based yield (needs data)"""
import sys
from .analyse import main

if __name__ == "__main__":
    if "--yield" in sys.argv:
        from .analyse import yield_report
        import json
        from .config import OUT
        rep = yield_report()
        (OUT / "yield_report.json").write_text(json.dumps(rep, indent=1))
        for r in rep["cameras"]:
            print(f'{r["camera"]:<18} Y {r["Y"]*100:5.1f}  '
                  f'Y_own {r["Y_own"]*100:5.1f}  sigma {r["sigma"]*100:5.1f}')
        print(f'mean sigma {rep["premium_mean"]*100:.1f} points')
    else:
        main()
