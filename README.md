# NetBox API Simulator to Ansible Inventory Generator

This Python application reads local YAML files that replicate NetBox API responses and generates Ansible inventory YAML files for deploying test environments. Uses YAML as infrastructure-as-code format for version control and Git-based workflows.

## Features

- Reads NetBox-style YAML data from local files (infrastructure as code)
- Generates structured Ansible inventory YAML files
- Supports multiple device roles (web servers, database servers, monitoring)
- Groups devices by role, site, and logical function
- Includes device-specific variables for Ansible playbooks
- YAML format enables easy version control and Git-based infrastructure management

## Test Environment Overview

The included sample data simulates a test environment with:

- **Application Servers**: 3 web application servers (web-app-01, web-app-02, web-app-03)
- **Database Servers**: 3 database servers (MySQL master/slave, PostgreSQL)
- **Monitoring Servers**: 2 Zabbix servers (main server and proxy)
- **Sites**: 2 datacenters (datacenter-01, datacenter-02)

## Project Structure

```
netbox_api_sim/
├── netbox_to_ansible.py    # Main Python application
├── requirements.txt        # Python dependencies
├── netbox_data/            # NetBox YAML data files (infrastructure as code)
│   ├── devices.yaml
│   ├── sites.yaml
│   ├── ip_addresses.yaml
│   └── interfaces.yaml
└── ansible_inventory/      # Generated Ansible inventory (created on run)
    └── hosts.yml
```

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

Run the application with default settings:
```bash
python netbox_to_ansible.py
```

This will:
- Read YAML files from `netbox_data/` directory
- Generate Ansible inventory in `ansible_inventory/hosts.yml`

### Custom Directories

Specify custom input and output directories:
```bash
python netbox_to_ansible.py --data-dir /path/to/yaml/files --output-dir /path/to/output
```

## NetBox YAML File Format

The application expects the following YAML files in the `netbox_data/` directory. These files use YAML format to enable infrastructure-as-code practices with Git version control.

### devices.yaml
Contains device information with the following structure:
- `id`: Unique device ID
- `name`: Device hostname
- `device_type`: Device type information
- `device_role`: Role of the device (e.g., "Web Application Server")
- `site`: Site/datacenter information
- `status`: Device status
- `primary_ip4`: Primary IPv4 address

### sites.yaml
Contains site/datacenter information.

### ip_addresses.yaml
Contains IP address assignments to devices and interfaces.

### interfaces.yaml
Contains network interface information for devices.

## Infrastructure as Code

The YAML format enables:
- **Version Control**: Track infrastructure changes in Git
- **Code Review**: Review infrastructure changes via pull requests
- **Collaboration**: Multiple team members can manage infrastructure declaratively
- **Audit Trail**: Full history of infrastructure changes
- **Human Readable**: Easier to read and edit than JSON

## Generated Ansible Inventory Structure

The generated inventory groups devices in multiple ways:

1. **By Device Role**: Direct grouping by NetBox device role
   - `Web Application Server`
   - `MySQL Database Server`
   - `PostgreSQL Database Server`
   - `Zabbix Monitoring Server`
   - `Zabbix Proxy Server`

2. **By Site**: Grouping by datacenter/site
   - `site_datacenter-01`
   - `site_datacenter-02`

3. **By Logical Function**: High-level groupings
   - `application_servers`: All web/app servers
   - `database_servers`: All database servers
   - `monitoring_servers`: All monitoring servers

### Device Variables

Each device in the inventory includes:
- `ansible_host`: IP address of the device
- `netbox_device_id`: Original NetBox device ID
- `device_type`: Device model/type
- `site`: Site name
- `role`: Device role
- `status`: Device status

Role-specific variables are also added:
- **Web/App Servers**: `http_port`, `https_port`
- **Database Servers**: `db_port`, `db_type`
- **Monitoring Servers**: `zabbix_port`, `zabbix_web_port`

## Example Ansible Usage

After generating the inventory, use it with Ansible:

```bash
# Ping all devices
ansible all -i ansible_inventory/hosts.yml -m ping

# Run playbook on all application servers
ansible-playbook -i ansible_inventory/hosts.yml deploy-app.yml --limit application_servers

# Deploy to specific site
ansible-playbook -i ansible_inventory/hosts.yml deploy.yml --limit site_datacenter-01

# Configure all database servers
ansible-playbook -i ansible_inventory/hosts.yml configure-db.yml --limit database_servers
```

## Customization

To customize the test environment:

1. Edit the YAML files in `netbox_data/` to add/modify devices
2. Follow the NetBox API response format (in YAML)
3. Commit changes to Git for version control
4. Re-run the application to regenerate the inventory

## Requirements

- Python 3.7+
- PyYAML >= 6.0

## License

This is a utility tool for test environment automation.
