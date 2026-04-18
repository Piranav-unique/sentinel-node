#!/bin/bash
# Remediation script for "Disk Full" issue
echo "Starting cleanup of simulation logs..."
rm -rf /home/piran/sentinel-node/simulations/testlogs/*
echo "Cleanup complete."
exit 0
