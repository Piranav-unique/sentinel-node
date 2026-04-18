#!/bin/bash
# Remediation script for "Unauthorized sudo execution"

LOG_FILE="/home/piran/sentinel-node/logs/remediation.log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

echo "[$TIMESTAMP] ALERT: Unauthorized sudo attempt detected! Executing lockdown..." >> $LOG_FILE

# Security Action: In a real system, you might lock the user or revoke sudo privileges.
# For this simulation, we log the event and simulate a successful mitigation.
echo "[$TIMESTAMP] SUCCESS: User 'guest' flagged. Security protocols engaged." >> $LOG_FILE

exit 0
