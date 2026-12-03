#!/bin/bash

#***********************************************************************************************************
#-----------------------------------------------------------------------------------------------------------
namd3=/Home/siv32/pga043/Software/NAMD_3.0.2_Source/Linux-x86_64-g++/namd3

mkdir -p logs fepout

$namd3 +p8 +devices 0 equil.namd > logs/equil.log 
$namd3 +p16 +devices 0 doublewide.namd > logs/doublewide-hmr.log 

exit 0
$namd3 +p16 +devices 0 forward-off.namd > logs/forward-off.log
$namd3 +p16 +devices 0 backward-off.namd > logs/backward-off.log
#$namd3 +p16 +devices 1 doublewide.namd > logs/doublewide.log 

