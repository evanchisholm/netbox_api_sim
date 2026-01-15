# Firewalld Configuration Guide

This document describes the firewall configuration system integrated into the NetBox to Ansible inventory generator.

## Overview

The system uses YAML-based firewall rules stored in `netbox_data/firewalld_rules.yaml` that are automatically included in the generated Ansible inventory as `host_vars`. An Ansible playbook then applies these rules to each host based on their role and security requirements.

## Firewall Rules Structure

Firewall rules are defined per device in `netbox_data/firewalld_rules.yaml` using the device name (with hyphens replaced by underscores) as the key.

### Example Rule Structure

```yaml
device_name:
  zones:
    - name: public
      default_zone: true
  services:
    - name: ssh
      source: "192.168.10.40/32"
      permanent: true
  ports:
    - port: "3306/tcp"
      source: "192.168.10.10/32"
      permanent: true
  rich_rules:
    - family: ipv4
      source_address: "192.168.10.21/32"
      port: "3306"
      protocol: tcp
      action: accept
      permanent: true
```

## Security Rules Implemented

### Database Servers
- **MySQL Servers (db-master-01, db-slave-01)**:
  - SSH only from management host (192.168.10.40)
  - MySQL port (3306) only from web application servers
  - Replication traffic between master and slave

- **PostgreSQL Server (db-postgres-01)**:
  - SSH only from management host
  - PostgreSQL port (5432) only from web-app-03

### Web Application Servers
- **web-app-01, web-app-02, web-app-03**:
  - HTTP/HTTPS open to all (public access)
  - SSH only from management host
  - Database access outbound to respective database servers

### Monitoring Servers
- **zabbix-server-01**:
  - HTTP/HTTPS open
  - SSH from management host
  - Zabbix server port (10051) open for agent connections

- **zabbix-proxy-01**:
  - SSH from management host
  - Zabbix port (10051) only from zabbix-server-01

### Management Host
- **mgmt-host-01**:
  - SSH allowed from all workstations
  - Acts as jump host for administrative access

### Workstations
- **workstation-01, workstation-02, workstation-03**:
  - SSH restricted to management host only
  - All other traffic rejected with logging
  - Highly restrictive security posture

## Using the Firewall Playbook

### Basic Usage

Apply firewall rules to all hosts:
```bash
ansible-playbook -i ansible_inventory/hosts.yml playbooks/configure_firewalld.yml
```

### Apply to Specific Groups

Apply to database servers only:
```bash
ansible-playbook -i ansible_inventory/hosts.yml playbooks/configure_firewalld.yml --limit database_servers
```

Apply to workstations:
```bash
ansible-playbook -i ansible_inventory/hosts.yml playbooks/configure_firewalld.yml --limit Workstation
```

### Dry Run (Check Mode)

Preview changes without applying:
```bash
ansible-playbook -i ansible_inventory/hosts.yml playbooks/configure_firewalld.yml --check
```

## Firewall Rule Components

### Zones
Define firewall zones for network segmentation:
```yaml
zones:
  - name: public
    default_zone: true
```

### Services
Enable predefined services (http, https, ssh, etc.):
```yaml
services:
  - name: ssh
    source: "192.168.10.40/32"  # Optional source restriction
    permanent: true
```

### Ports
Open specific ports with optional source restrictions:
```yaml
ports:
  - port: "3306/tcp"
    source: "192.168.10.10/32"  # Only from this IP
    permanent: true
```

### Rich Rules
Advanced firewall rules with complex matching:
```yaml
rich_rules:
  - family: ipv4
    source_address: "192.168.10.50/32"
    destination_address: "192.168.10.40/32"
    port: "22"
    protocol: tcp
    action: accept
    permanent: true
    log:
      prefix: "workstation-ssh"
```

## Customizing Firewall Rules

1. Edit `netbox_data/firewalld_rules.yaml`
2. Add or modify rules for your devices
3. Regenerate the inventory:
   ```bash
   python3 netbox_to_ansible.py
   ```
4. Apply the rules:
   ```bash
   ansible-playbook -i ansible_inventory/hosts.yml playbooks/configure_firewalld.yml
   ```

## Verification

Check firewall status on a host:
```bash
ansible db-master-01 -i ansible_inventory/hosts.yml -m command -a "firewall-cmd --list-all" -b
```

Check specific port access:
```bash
ansible db-master-01 -i ansible_inventory/hosts.yml -m command -a "firewall-cmd --list-ports" -b
```

## Best Practices

1. **Principle of Least Privilege**: Only open ports and services that are necessary
2. **Source Restrictions**: Always specify source IPs when possible
3. **Logging**: Enable logging on restrictive rules for audit trails
4. **Testing**: Use `--check` mode before applying rules to production
5. **Documentation**: Document why each rule exists in the YAML comments

## Troubleshooting

### Rules Not Applying
- Verify firewalld is installed and running
- Check that rules are in the inventory: `grep firewalld_rules ansible_inventory/hosts.yml`
- Review playbook output for errors

### Connection Issues
- Ensure management host can SSH to all servers
- Verify source IP restrictions match actual network topology
- Check firewall logs: `journalctl -u firewalld`

### Rich Rules Not Working
- Verify YAML syntax is correct
- Check rule order (more specific rules should come first)
- Test rules manually with `firewall-cmd`
