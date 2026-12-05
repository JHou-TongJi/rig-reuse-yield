#!/usr/bin/env python3
"""reproduce_revision.py -- print every table added or changed in the major
revision, from the released result files alone.

    python tools/analysis/reproduce_revision.py

Reads only results/loco.json, results/rev14.json and results/certificate.json,
all of which are in this repository. No private inputs are required.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, '..', '..', 'results')

ORDER = ['CAM_BACK_LEFT', 'CAM_FRONT_LEFT', 'CAM_FRONT_RIGHT', 'CAM_BACK_RIGHT',
         'CAM_BACK', 'CAM_FRONT_WIDE', 'CAM_FRONT_NARROW']


def load(name):
    with open(os.path.join(RESULTS, name)) as f:
        return json.load(f)


def table_loco(loco):
    print('Table 10b. Leave-one-camera-out yield.')
    print(f"{'camera':<18}{'Y(1.0)':>9}{'Y(1.25)':>9}{'frame':>8}{'sample':>8}")
    for c in loco:
        print(f"{c['name']:<18}{c['Y1']:>8.1%}{c['Y125']:>9.1%}"
              f"{c['frame']:>8.1%}{c['sample']:>8.1%}")
    mean = sum(c['Y125'] for c in loco) / len(loco)
    print(f"{'rig mean':<18}{'':>9}{mean:>9.1%}")
    print(f"same-name rig mean for comparison: 96.9%\n")


def table_alpha(rev):
    print('Table 8b. Alpha sensitivity of the served-by count N(j).')
    alphas = ['1.0', '1.05', '1.1', '1.25', '1.5', '2.0']
    print(f"{'camera':<18}" + ''.join(f"{a:>7}" for a in alphas))
    for i, name in enumerate(ORDER):
        print(f"{name:<18}" + ''.join(f"{rev['served_by_alpha'][a][i]:>7d}" for a in alphas))
    print()


def table_theta_gaps(rev):
    print('Nearest angular-resolution neighbour and its gap.')
    for name in ORDER:
        g = rev['theta_gaps'][name]
        print(f"{name:<18}{g['nearest']:<18}{g['nearest_deg']:>12.2e} deg")
    print()


def table_pitch(rev):
    print('Table 11b. Pitch sweep.')
    for alpha in ('1.0', '1.25'):
        print(f"  alpha = {alpha}")
        for ang, mean, per in rev['pitch'][alpha]:
            print(f"    pitch {ang:+3d} deg   rig mean {mean:.1%}")
    print()


def table_by_range(rev):
    print('By-range single-source fraction (rig mean).')
    print(f"{'range (m)':<14}{'samples':>9}{'1 source':>10}{'>=2':>8}")
    for b in rev['by_range']:
        print(f"{b['lo']:>3}-{b['hi']:<10}{b['n']:>9d}{b['single']:>9.1%}{b['ge2']:>8.1%}")
    print()


def table_relace(rev):
    print('Re-lacing: scene-dependent yield.')
    built = rev['relace_yield']['as-built']['mean']
    print(f"  as-built          {built:.2%}")
    for ang in ('10', '20', '30'):
        y = rev['relace_yield'][ang]['mean']
        print(f"  re-laced {ang:>2} deg   {y:.2%}   ({100*(y-built):+.2f} pp)")
    print()


def table_certificate(cert):
    print(f"Table 14. Feasibility certificate at alpha_eval = {cert['alpha_eval']}.")
    print(f"{'camera':<18}{'verdict':<11}{'yaw m.':>8}{'lens k':>8}{'height':>8}")
    for c in cert['cameras']:
        print(f"{c['name']:<18}{c['verdict']:<11}"
              f"{c['yaw_margin']:>7.1f}{c['kmax_alpha'][cert['alpha_eval']]:>8.3f}"
              f"{c['height_margin']:>8.3f}")
    print(f"\nservable {cert['n_servable']}, marginal {cert['n_marginal']}, "
          f"orphaned {cert['n_orphaned']}")
    print(f"tolerances: yaw {cert['tol']['yaw']} deg, lens {cert['tol']['lens']:.0%}, "
          f"height {cert['tol']['height']} m, floor Y* = {cert['ystar']:.0%}\n")


def main():
    loco = load('loco.json')
    rev = load('rev14.json')
    cert = load('certificate.json')

    table_loco(loco)
    table_alpha(rev)
    table_theta_gaps(rev)
    table_pitch(rev)
    table_by_range(rev)
    table_relace(rev)
    table_certificate(cert)


if __name__ == '__main__':
    main()
