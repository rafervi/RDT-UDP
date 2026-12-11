#!/usr/bin/env bash
# Runs ONE experiment: starts server + proxy, runs the client, saves all three logs, stops everything.
#
# Usage:   bash run_experiment.sh <name> <loss> <delay> <corruption> <num_messages> <interval>
# Example: bash run_experiment.sh e1_new 0.3 0 0 20 0.3
#
# To run the ORIGINAL code instead (baseline), point to the old files:
#   SERVER=baseline/udp_server.py CLIENT=baseline/udp_client.py bash run_experiment.sh e1_orig 0.3 0 0 20 0.3
#
# Windows: run it in Git Bash/WSL, or type the three commands by hand (see the steps).

NAME=$1; LOSS=$2; DELAY=$3; CORR=$4; NUM=$5; INTERVAL=$6
SERVER=${SERVER:-udp_server.py}
CLIENT=${CLIENT:-udp_client.py}
PROXY=${PROXY:-udp_proxy.py}
PY=${PY:-python3}
SERVER_PORT=9999
PROXY_PORT=8888

mkdir -p results

$PY -u "$SERVER" --port $SERVER_PORT > "results/${NAME}_server.txt" 2>&1 &
SERVER_PID=$!
$PY -u "$PROXY" --target-ip 127.0.0.1 --target-port $SERVER_PORT --listen-port $PROXY_PORT \
    --loss "$LOSS" --delay "$DELAY" --corruption "$CORR" > "results/${NAME}_proxy.txt" 2>&1 &
PROXY_PID=$!
sleep 1

$PY -u "$CLIENT" --server-port $PROXY_PORT --num-messages "$NUM" --interval "$INTERVAL" | tee "results/${NAME}_client.txt"

sleep 1
kill $SERVER_PID $PROXY_PID 2>/dev/null
wait 2>/dev/null
echo
echo "Logs saved: results/${NAME}_client.txt  results/${NAME}_server.txt  results/${NAME}_proxy.txt"
