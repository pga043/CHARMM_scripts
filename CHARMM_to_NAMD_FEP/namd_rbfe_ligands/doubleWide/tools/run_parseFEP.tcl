#!/bin/env tclsh 

source /Home/siv32/pga043/Software/parseFEP/parseFEP.tcl

set ::ParseFEP::dispindex 0

parsefep -forward ../forward-off.fepout -backward ../backward-off.fepout -bar -entropy
