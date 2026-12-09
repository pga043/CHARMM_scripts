import sys
import numpy as np
import pymbar
from pymbar import *
import seaborn as sns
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


def check_convergence(frwd,bcwd,nframes,throttle=1):
    """
    input frwd = dU
        bcwd = dU
    calculate free energies every `throttle` number of frames.
    """

    Uf = frwd
    Ub = bcwd

    frameList = []
    ddGList = []
    uncList = []
    overlapList = []
    for frame in range(nframes):
        if frame % throttle == 0 and frame != 0:
            # Capture frame index
            frameList.append(frame+1)
            
            # Instantiate MBAR object
            #mbar = MBAR(u_kn,N_k, initialize='BAR', verbose=True)
            result = pymbar.other_estimators.bar(Uf[:frame], Ub[:frame], compute_uncertainty=True, maximum_iterations=1000)

            # Get free energy/uncertainty in kcal/mol
            fe = result['Delta_f']/beta
            unc = result['dDelta_f']/beta

            # Get overlap
            overlap = pymbar.other_estimators.bar_overlap(Uf[:frame], Ub[:frame])
            #overlap = overlap['matrix'][0,0]
            
            ddGList.append(fe)
            uncList.append(unc)
            overlapList.append(overlap)
            
    return frameList, ddGList, uncList, overlapList

#==================================================================
temp = 298.15
beta = 1/(0.001987204259*temp)
throttle = 100

lam, frwd_dU, bcwd_dU = ensemblesFromDoubleWide(sys.argv[1])

for i, (frwd, bcwd) in enumerate(zip(frwd_dU, reversed(bcwd_dU))):
    j = i + 1
    print(f'win{i} -> win{j}')
    if len(frwd) > 500:
        throttle = 100
    else:
        throttle = 50
    frameList, ddGList, uncList, overlapList = check_convergence(frwd, bcwd, nframes=len(frwd),throttle=throttle)
    dG = ddGList[-1]
    ddG = uncList[-1]
    print('BAR free energy difference is {:.3f} +- {:.3f} kcal/mol'.format(dG, ddG)) # unit: kcal/mol
    print(f'Overlap between forward and reverse distributions is: {round(overlapList[-1]*100, 2)}')
    plt.plot(frameList,ddGList, label='BAR free energy difference is {:.3f} +- {:.3f} kcal/mol'.format(dG, ddG))
    plt.errorbar(frameList, ddGList, yerr=uncList,fmt='o')
    plt.title(f'Convergence Analysis for win{i} -> win{j}',fontsize=15)
    plt.xlabel('Frame Index',fontsize=12)
    plt.ylabel('Free Energy (kcal/mol)',fontsize=12)
    plt.legend()
    plt.tight_layout()
    #plt.savefig(f's1s{sub1}.s2s{sub2}.pdf', dpi=300)
    plt.show()

quit()
