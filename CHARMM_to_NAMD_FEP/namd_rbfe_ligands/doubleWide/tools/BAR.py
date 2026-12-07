#!/usr/bin/env python3
# Edited by Claude (Sonnet 5.5), 2026-12-07 10:44 | Claude license: UiB
# Change: --backward is now optional; without it the single double-wide .fepout is read
#         (forward from FepEnergy, backward from FepE_back) via ensemblesFromDoubleWide().
# Edited by Claude (Sonnet 5.5), 2026-12-07 | Claude license: UiB
# Change: added seeded block-bootstrap error estimate (--nboot, --block, --seed) and two
#         error columns (per-window and cumulative) in the output table.
import numpy as np
import argparse

'''
https://github.com/HanatoK/FEP_BAR
'''

def ensemblesFromOutput(outputfile):
    ensembles = []
    lambda_intervals = []
    with open(outputfile, 'r') as fInput:
        ensemble = []
        start_collecting = False
        for line in fInput:
            if line.startswith('#NEW FEP WINDOW'):
                ensemble = []
                lambda_start = float(line.split()[6])
                lambda_end = float(line.split()[8])
                lambda_intervals.append(np.array([lambda_start, lambda_end]))
            if line.startswith('FepEnergy:') and start_collecting:
                fields = line.split()
                ensemble.append(float(fields[6]))
            if line.startswith('#STARTING COLLECTION'):
                start_collecting = True
            if line.startswith('#Free energy change'):
                start_collecting = False
                if ensemble:
                    ensembles.append(np.array(ensemble))
    return lambda_intervals, ensembles

def ensemblesFromDoubleWide(outputfile):
    # double-wide file: the window at lambda_k holds forward dU (FepEnergy, to lambda_k+1)
    # and backward dU (FepE_back, to lambda_k-1). The last window (1 -> 0.96) holds only
    # FepEnergy, which is the backward data of the last interval.
    windows = []
    with open(outputfile, 'r') as fInput:
        start_collecting = False
        for line in fInput:
            if line.startswith('#NEW FEP WINDOW'):
                lam = (float(line.split()[6]), float(line.split()[8]))
                fwd, back = [], []
            if line.startswith('#STARTING COLLECTION'):
                start_collecting = True
            if start_collecting and line.startswith('FepEnergy:'):
                fwd.append(float(line.split()[6]))
            if start_collecting and line.startswith('FepE_back:'):
                back.append(float(line.split()[6]))
            if line.startswith('#Free energy change'):
                start_collecting = False
                windows.append((lam, np.array(fwd), np.array(back)))
    n = len(windows) - 1
    lambda_intervals = [np.array(windows[k][0]) for k in range(n)]
    forward = [windows[k][1] for k in range(n)]
    backward = [windows[k + 1][2] for k in range(n - 1)] + [windows[n][1]]
    # return backward in backward-simulation order (main reverses it again)
    return lambda_intervals, forward, backward[::-1]

# debug the data reading
def showEnsembles(ensembles, title):
    print(title)
    print('#' + '=' * 80)
    print(f'#Number of windows: {len(ensembles)}')
    for i, ensemble in enumerate(ensembles):
        print(f'#Samples in window {i:3d}: {len(ensemble)}')
    print('#' + '=' * 80)
    # print('\n')


def Fermi(x):
    return 1.0 / (1.0 + np.exp(x))

def estimateDeltaA(forward_deltaU, backward_deltaU, C, beta):
    numerator = np.mean(Fermi(-1.0 * beta * (backward_deltaU - C)))
    denominator = np.mean(Fermi(1.0 * beta * (forward_deltaU - C)))
    deltaA = np.log(numerator / denominator) / beta + C
    return deltaA

def estimateC(deltaA, N_forward, N_backward, beta):
    C = deltaA + 1.0 / beta * np.log(N_backward / N_forward)
    return C

def BAR(forward_deltaU, backward_deltaU, beta, maxIterations, tolerance):
    C = 0
    iteration = 1
    while iteration < maxIterations:
        C_previous = C
        deltaA = estimateDeltaA(forward_deltaU, -1.0 * backward_deltaU, C, beta)
        C = estimateC(deltaA, len(forward_deltaU), len(backward_deltaU), beta)
        error = np.abs(C_previous - C)
        if error < tolerance:
            break
        iteration = iteration + 1
    if iteration >= maxIterations:
        print(f'Warning: BAR does not converge in {maxIterations} iterations!')
    return deltaA


def bootstrapError(forward_deltaU, backward_deltaU, beta, rng, nboot, block):
    # block bootstrap (keeps time correlation); returns std of BAR deltaA over resamples
    def resample(x):
        n = len(x)
        nblocks = max(n // block, 1)
        starts = rng.integers(0, max(n - block, 0) + 1, nblocks)
        idx = (starts[:, None] + np.arange(min(block, n))).ravel()
        return x[idx]
    est = [BAR(resample(forward_deltaU), resample(backward_deltaU), beta, 10000, 1e-7)
           for _ in range(nboot)]
    return np.std(est, ddof=1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--forward', type=str, help='forward fepout file')
    parser.add_argument('--backward', type=str, default=None, help='backward fepout file (omit if --forward is a double-wide fepout)')
    parser.add_argument('--kbt', default=(300.0*0.0019872041), type=float, help='temperature multiplied with the Boltzmann constant')
    parser.add_argument('--nboot', default=200, type=int, help='number of bootstrap samples for the error estimate')
    parser.add_argument('--block', default=20, type=int, help='block size for the block bootstrap')
    parser.add_argument('--seed', default=42, type=int, help='random seed (fixed for reproducible errors)')
    args = parser.parse_args()

    current_beta = 1.0 / args.kbt
    if args.backward is None:
        forward_lambda, forward_ensembles, backward_ensembles = ensemblesFromDoubleWide(args.forward)
    else:
        forward_lambda, forward_ensembles = ensemblesFromOutput(args.forward)
        backward_lambda, backward_ensembles = ensemblesFromOutput(args.backward)
    # print(forward_lambda)
    # print(backward_lambda)
    print('#' + '=' * 80)
    showEnsembles(forward_ensembles, '#Forward:')
    showEnsembles(backward_ensembles, '#Backward:')

    rng = np.random.default_rng(args.seed)
    deltaA = []
    deltaA_err = []
    for i, (forward_deltaU, backward_deltaU) in enumerate(zip(forward_ensembles, reversed(backward_ensembles))):
        deltaA_i = BAR(forward_deltaU, backward_deltaU, current_beta, 10000, 1e-7)
        deltaA.append(deltaA_i)
        deltaA_err.append(bootstrapError(forward_deltaU, backward_deltaU, current_beta, rng, args.nboot, args.block))

    print('#' + ' ' * 18 + 'Bennett Acceptance Ratio (BAR) Estimator')
    print('#' + '=' * 80)
    print(f'#{"λ":>14s} {"Δλ":>18s} {"ΔA":>18s} {"ΔΔA":>18s} {"σ(ΔΔA)":>18s} {"σ(ΔA)":>18s}')
    lambda_start = forward_lambda[0][0]
    print(f'{lambda_start:>15.7f} {" ":>18s} {0:>18.7f} {" ":>18s}')
    A = 0
    var = 0
    for i,x in enumerate(deltaA):
        lambda_start = forward_lambda[i][1]
        delta_lambda = forward_lambda[i][1] - forward_lambda[i][0]
        A += x
        var += deltaA_err[i] ** 2
        print(f'{lambda_start:>15.7f} {delta_lambda:>18.7f} {A:>18.7f} {x:>18.7f} {deltaA_err[i]:>18.7f} {np.sqrt(var):>18.7f}')
    print('#' + '=' * 80)
