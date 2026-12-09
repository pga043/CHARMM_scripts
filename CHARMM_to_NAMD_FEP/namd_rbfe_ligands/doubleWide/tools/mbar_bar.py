import sys, os
import numpy as np
import pymbar
from pymbar import *

# conda activate openmm

"""
E = original potential energy (kcal/mol)
U = E/kB*T  => unitless

F = -ln integral{ exp (-U)}dx  => reduced free energy (unitless) : MBAR will print this

Free energy = kB*T*F

"""

kB=0.0019872041 # unit: kcal/(mol*K)
T=298           # unit: K
verbose = True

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
ddG_list = []

for i, (frwd, bcwd) in enumerate(zip(frwd_dU, reversed(bcwd_dU))):
	
    Uf = frwd / (float(kB) * float(T)) 
    Ub = bcwd / (float(kB) * float(T))
    #print(Uf, Ub)
    #quit()

#---------------- Bennett acceptance ratio ------------------------ #
    bar = pymbar.other_estimators.bar(Uf, Ub, compute_uncertainty=True, maximum_iterations=1000)
    dG = bar['Delta_f'] * (float(kB) * float(T)) # kcal/mol
    ddG = bar['dDelta_f'] * (float(kB) * float(T))
	
	#print(bar['Delta_f'])
	#print(bar['dDelta_f'])
	#print('BAR free energy difference is {:.3f} +- {:.3f} kT'.format(bar['Delta_f'], bar['dDelta_f']))
    print('BAR free energy difference is {:.3f} +- {:.3f} kcal/mol'.format(dG, ddG))
    bar_list.append(dG)
    ddG_list.append(ddG)

    # overlap – The overlap: 0 denotes no overlap, 1 denotes complete overlap
    if verbose == True:
        #print('Definition:: The overlap: 0 denotes no overlap, 1 denotes complete overlap')
        print('The overlap between is {:.6f}'.format(pymbar.other_estimators.bar_overlap(Uf, Ub)))

ddG = round(np.sqrt(np.sum(np.asarray(ddG_list) ** 2)), 3)

print('#' + '=' * 80)
print('#' + ' ' * 18 + 'Bennett Acceptance Ratio (BAR) Estimator from pyMBAR package')
print('#' + '=' * 80)
print(f'total free energy difference is {round(sum(bar_list),3)} +- {ddG} kcal/mol')
print('#' + '=' * 80) 

quit()
