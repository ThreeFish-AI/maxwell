#!/bin/bash
# gates.sh <guided-learn 目录> <输出目录> <组名> <脚本名,逗号分隔>：一组自己抽、自己建夹具、自己跑
G=$1; O=$2/$3; mkdir -p "$O"; P=$G/evals/scripts/gate_regression.py; t=$(date +%s)
{ python3 -I -B "$P" extract --out "$O" && python3 -I -B "$P" build-fixtures --out "$O" && python3 -I -B "$P" run --out "$O" --only "$4"; } > "$2/$3.log" 2>&1; c=$?
echo "$3 退出码 $c，$(( $(date +%s) - t )) 秒"
