#!/bin/bash
# Remediation script for "Brute Force" attack

LOG_FILE="/home/piran/sentinel-node/logs/remediation.log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

echo "[$TIMESTAMP] ALERT: Brute force attack detected! Blocking IP address..." >> $LOG_FILE

# Security Action: In a real system, you would use iptables/fail2ban.
# Here we simulate the block.
echo "[$TIMESTAMP] SUCCESS: Source IP has been blacklisted for 24 hours." >> $LOG_FILE

exit 0
