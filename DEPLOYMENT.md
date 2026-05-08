# OPERATION NETGUARD - Enterprise Deployment Guide

## Executive Summary

OPERATION NETGUARD is a production-ready, offline network intrusion detection system for enterprise environments. This guide covers deployment, configuration, monitoring, and integration for SOC teams.

---

## System Architecture for Enterprise

### Deployment Topology

```
┌─────────────────────────────────────────────┐
│   Network Tap / Switch Mirror (SPAN)        │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  Monitoring Interface (Dedicated NIC)       │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│   OPERATION NETGUARD Server                 │
│   ├─ Real-time threat detection             │
│   ├─ Local threat database (offline)        │
│   ├─ Geolocation enrichment                 │
│   └─ Alert generation                       │
└─────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────┐
│   SIEM Integration                           │
│   ├─ Syslog forwarding (UDP 514)             │
│   ├─ Splunk HTTP Event Collector            │
│   ├─ ELK Stack (Elasticsearch)               │
│   └─ Centralized dashboard                   │
└──────────────────────────────────────────────┘
```

### Hardware Specifications

#### Minimum (Small Deployment)
- **CPU**: 4 cores @ 2.0 GHz
- **RAM**: 8 GB
- **Storage**: 200 GB
- **Network**: 1× 1Gbps dedicated monitoring interface

#### Recommended (Medium Deployment)
- **CPU**: 8-12 cores @ 2.5+ GHz
- **RAM**: 16-32 GB
- **Storage**: 1 TB SSD (for logs + threat DB)
- **Network**: 1× 10Gbps monitoring interface (for high-traffic networks)

#### High-Performance (Large Enterprise)
- **CPU**: 16+ cores @ 3.0+ GHz
- **RAM**: 64+ GB
- **Storage**: 2-4 TB SSD (RAID-1 for redundancy)
- **Network**: 2× 10Gbps NICs (failover + redundancy)

---

## Installation for Production

### Step 1: System Preparation

**Ubuntu 20.04 LTS (Recommended for servers)**

```bash
# Update system packages
sudo apt-get update
sudo apt-get upgrade -y

# Install system dependencies
sudo apt-get install -y \
    python3.10 \
    python3.10-venv \
    python3-pip \
    libpcap-dev \
    git \
    curl \
    wget

# Create dedicated user for monitoring
sudo useradd -m -s /bin/bash netguard
sudo usermod -aG pcap netguard  # Allows packet capture without root
```

**Windows Server 2022**

```powershell
# Install Python 3.10
# Download from: https://www.python.org/downloads/

# Install Npcap (packet capture library)
# Download from: https://nmap.org/npcap/

# Install Git
# Download from: https://git-scm.com/
```

### Step 2: Application Installation

```bash
# Clone repository
cd /opt
sudo git clone <repository-url> netguard
cd netguard

# Create virtual environment
sudo python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set permissions
sudo chown -R netguard:netguard /opt/netguard
sudo chmod -R 755 /opt/netguard
```

### Step 3: Database Setup

**Threat Intelligence Database**

```bash
# Create databases directory
mkdir -p /var/lib/netguard/databases

# Option A: Download from threat feed
curl https://abuse.ch/feeds/url/ \
    | awk '{print $1}' | sort -u \
    > /var/lib/netguard/databases/threats.txt

# Option B: Use internal threat feed
cp /path/to/internal/threats.txt /var/lib/netguard/databases/

# Validate database
wc -l /var/lib/netguard/databases/threats.txt
head -20 /var/lib/netguard/databases/threats.txt
```

**GeoIP Database**

```bash
# Register for free MaxMind account
# https://www.maxmind.com/geoip2/geoip2-city

# Download GeoLite2-City.mmdb
wget -O /tmp/GeoLite2-City.tar.gz \
    "https://download.maxmind.com/app/geoip_download?..."

# Extract and place
tar -xzf /tmp/GeoLite2-City.tar.gz
cp GeoLite2-City_*/GeoLite2-City.mmdb /var/lib/netguard/databases/

# Set permissions
chmod 644 /var/lib/netguard/databases/*.mmdb
chmod 644 /var/lib/netguard/databases/threats.txt
```

### Step 4: Configuration for Production

Edit `/opt/netguard/config.py`:

```python
# Network interface for traffic mirroring
PACKET_SNIFFER_INTERFACE = "eth1"  # Dedicated monitoring interface

# Threat detection settings
ALERT_COOLDOWN_PERIOD = 300  # 5 minutes (reduce duplicate alerts)
MAX_THREAT_LOG_LINES = 50000  # Larger for production

# Logging
ENABLE_DEBUG_LOGGING = False  # Disable debug in production
LOG_MAX_SIZE = 100 * 1024 * 1024  # 100 MB per log file
LOG_BACKUP_COUNT = 10  # Keep 10 rotated logs

# Performance tuning
THREAD_POOL_SIZE = 8
QUEUE_MAX_SIZE = 10000
```

---

## Service Management

### Systemd Service (Linux)

Create `/etc/systemd/system/netguard.service`:

```ini
[Unit]
Description=OPERATION NETGUARD Network Intrusion Monitor
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=netguard
WorkingDirectory=/opt/netguard
ExecStart=/opt/netguard/venv/bin/python main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=netguard

# Security settings
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes

[Install]
WantedBy=multi-user.target
```

**Enable and start service:**

```bash
sudo systemctl daemon-reload
sudo systemctl enable netguard
sudo systemctl start netguard
sudo systemctl status netguard
```

### Windows Service

Create `install_service.ps1`:

```powershell
# Run as Administrator
$serviceName = "NetguardMonitor"
$pythonPath = "C:\netguard\venv\Scripts\python.exe"
$scriptPath = "C:\netguard\main.py"

New-Service -Name $serviceName `
    -BinaryPathName "$pythonPath $scriptPath" `
    -DisplayName "OPERATION NETGUARD" `
    -StartupType Automatic

# Start service
Start-Service -Name $serviceName
```

---

## Monitoring & Alerting

### Log Forwarding to SIEM

**Syslog Configuration (for Splunk/ELK)**

Modify `config.py` to add syslog handler:

```python
import logging
import logging.handlers

syslog_handler = logging.handlers.SysLogHandler(
    address=('siem-server.company.com', 514),
    facility=logging.handlers.SysLogHandler.LOG_LOCAL0
)
logger.addHandler(syslog_handler)
```

**Log Format for Parsing**

All threat alerts follow:
```
[YYYY-MM-DD HH:MM:SS] [ALERT] Process <APP_NAME> attempted connection to <BLOCKED_IP>. Action: LOGGED.
```

### Integration Examples

**Splunk**

```xml
[netguard]
sourcetype = netguard:alert
source = /var/log/netguard.log
```

**Elasticsearch/Kibana**

```json
{
  "index_patterns": ["netguard-*"],
  "settings": {
    "number_of_shards": 1,
    "number_of_replicas": 1
  },
  "mappings": {
    "properties": {
      "timestamp": { "type": "date" },
      "alert_type": { "type": "keyword" },
      "threat_ip": { "type": "ip" },
      "process_name": { "type": "keyword" }
    }
  }
}
```

### Dashboard Setup

**Key Metrics to Monitor**

1. **Threat Detection Rate**: Threats per hour/day
2. **Blocked Applications**: Top processes attempting malicious connections
3. **Threat IPs**: Geographic distribution of detected threats
4. **System Health**: Memory usage, packet processing rate
5. **Alert Volume**: Deduplicated vs. total alerts

---

## Performance Optimization

### For High-Traffic Networks (1M+ pps)

```python
# config.py optimizations

# Reduce packet queue (let some drop if buffer full)
QUEUE_MAX_SIZE = 5000  # Down from 10000

# Increase mapper interval (accept slight delay)
PROCESS_MAPPER_INTERVAL = 2000  # 2 seconds instead of 1

# Reduce log retention
MAX_THREAT_LOG_LINES = 10000  # Smaller log window

# Batch alerts
ALERT_COOLDOWN_PERIOD = 600  # 10 minutes between duplicates
```

### Database Optimization

**Threat Database Indexing**

For >1M IPs, use binary search tree instead of hash set:

```python
# In core/database.py - replace set with trie or btree
import pygtrie

self._threat_trie = pygtrie.StringTrie()
# Build from CIDR ranges for O(log n) lookup
```

### Memory Profiling

```bash
# Install memory profiler
pip install memory-profiler

# Run with memory tracking
mprof run -o profile.dat main.py
mprof plot profile.dat
```

---

## Security Hardening

### Network Isolation

- Deploy monitoring server on isolated VLAN
- No outbound access to internet
- Inbound: Only mirrored traffic on management interface

### File Permissions

```bash
# Secure log files
chmod 600 /var/log/netguard/*
chown netguard:netguard /var/log/netguard/*

# Secure threat database
chmod 444 /var/lib/netguard/databases/threats.txt
```

### Audit Logging

```bash
# Enable auditd for system call monitoring
sudo apt-get install auditd
sudo auditctl -w /opt/netguard -p wa -k netguard_changes
```

### SELinux/AppArmor Policy

Create `/etc/apparmor.d/usr.bin.netguard`:

```
#include <tunables/global>

/usr/bin/python3 /opt/netguard/main.py {
  #include <abstractions/base>
  #include <abstractions/nameservice>
  
  /opt/netguard/ r,
  /opt/netguard/** r,
  /var/lib/netguard/databases/ r,
  /var/lib/netguard/databases/** r,
  /var/log/netguard.log w,
  /proc/net/tcp r,
  /proc/net/tcp6 r,
  network raw,
}
```

---

## Backup & Recovery

### Backup Strategy

```bash
# Daily threat database backup
0 2 * * * cp /var/lib/netguard/databases/threats.txt \
            /backup/threats_$(date +\%Y\%m\%d).txt

# Compress old logs weekly
0 3 * * 0 tar -czf /backup/logs_$(date +\%Y\%m\%d).tar.gz \
            /var/log/netguard/*.log
```

### Disaster Recovery

```bash
# Restore from backup
cp /backup/threats_20260503.txt /var/lib/netguard/databases/threats.txt
systemctl restart netguard
```

---

## Maintenance & Updates

### Weekly Tasks

1. Review threat detection statistics
2. Check alert accuracy
3. Monitor false positive rate
4. Verify log rotation

### Monthly Tasks

1. Update threat intelligence database
2. Review and prune old logs
3. Update MaxMind GeoIP database
4. Security patching (OS + Python)

### Quarterly Tasks

1. Capacity planning review
2. Disaster recovery test
3. Security audit
4. Performance benchmarking

---

## Troubleshooting Enterprise Deployments

### High CPU Usage

**Check packet rate:**
```bash
tcpdump -i eth1 -n "tcp or udp" | wc -l
```

**Solution**: Increase interval times in config.py

### Memory Exhaustion

**Monitor memory:**
```bash
watch -n 1 'ps aux | grep python | grep netguard'
```

**Solution**: Reduce QUEUE_MAX_SIZE or log rotation time

### Missed Detections

**Verify threat database:**
```bash
# Test IP lookup
python3 -c "from core.database import get_threat_database; \
    db = get_threat_database(); \
    db.load_from_file('data/databases/threats.txt'); \
    print(db.is_blocked('192.0.2.1'))"
```

**Solution**: Ensure threats.txt is updated

---

## Compliance & Auditing

### SOC2 Compliance

- ✅ Audit logging enabled
- ✅ Access controls via Unix permissions
- ✅ Offline operation (no data exfiltration)
- ✅ Source code available for review

### PCI-DSS Requirements

- ✅ Real-time threat monitoring
- ✅ Comprehensive logging
- ✅ Incident response capability
- ✅ Regular security reviews

### Documentation

Maintain:
- Change log of threat database updates
- Incident records with timestamps
- System access audit trail
- Configuration version history

---

## Support & Escalation

### Support Levels

| Issue | Response Time | Resolution |
|-------|---|---|
| Critical (System Down) | 1 hour | 4 hours |
| High (Limited Detection) | 4 hours | 1 day |
| Medium (Performance) | 1 day | 1 week |
| Low (Enhancement) | Best effort | On request |

### Escalation Procedure

1. Check logs: `/var/log/netguard.log`
2. Review config: `/opt/netguard/config.py`
3. Run diagnostics: `systemctl status netguard`
4. Contact SOC team with logs

---

**Version**: 1.0.0  
**Last Updated**: May 3, 2026  
**Classification**: Enterprise Documentation
