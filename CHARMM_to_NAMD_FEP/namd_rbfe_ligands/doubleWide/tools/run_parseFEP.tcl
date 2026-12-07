#!/bin/env tclsh 

#source /Home/siv32/pga043/Software/parseFEP/parseFEP.tcl
source /Data/cbu/cbureuterfs/pga043/postdoc/fabf/fep/namd_files/tools/parseFEP.tcl

set ::ParseFEP::dispindex 0

parsefep -doublewide ../rep3/dw-hmr-off.fepout -bar -entropy
 
#-forward ../forward-off.fepout -backward ../backward-off.fepout -bar -entropy
