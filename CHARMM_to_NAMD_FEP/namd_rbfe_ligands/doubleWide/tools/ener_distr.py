import sys
import numpy as np
import matplotlib.pyplot as plt


# this function is from Claude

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
# Claude function ends

lam, frwd_dU, bcwd_dU = ensemblesFromDoubleWide(sys.argv[1])
bar_list = []

for i, (frwd, bcwd) in enumerate(zip(frwd_dU, reversed(bcwd_dU))):
    j = i + 1
    print(f'win{i+1} -> win{j+1}')

    plt.hist(frwd, bins=50, density=True, label='forward')
    plt.hist(-bcwd, bins=50, density=True, label='backward')
    plt.title(f'Energy Difference Distributions')
    plt.xlabel(r'$\Delta$U (kcal/mol)',fontsize=12)
    plt.ylabel('Count',fontsize=12)
    plt.legend()
    plt.tight_layout()
    plt.show()

quit()
