#!/usr/bin/env python3
"""
NetBox API Simulator to Ansible Inventory Generator

This application reads local YAML files that replicate NetBox API responses
and generates Ansible inventory YAML files for deploying test environments.
Uses YAML as infrastructure-as-code format for version control.
"""

import os
import yaml
from pathlib import Path
from typing import Dict, List, Any


class NetBoxToAnsible:
    """Converts NetBox YAML data to Ansible inventory format."""
    
    def __init__(self, data_dir: str = "netbox_data", output_dir: str = "ansible_inventory"):
        self.data_dir = Path(data_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Data storage
        self.devices = []
        self.sites = []
        self.ip_addresses = []
        self.interfaces = []
        self.firewall_rules = {}
        
    def load_yaml_file(self, filename: str) -> List[Dict[str, Any]]:
        """Load and parse a YAML file."""
        filepath = self.data_dir / filename
        if not filepath.exists():
            print(f"Warning: {filepath} not found, skipping...")
            return []
        
        with open(filepath, 'r') as f:
            return yaml.safe_load(f) or []
    
    def load_yaml_dict(self, filename: str) -> Dict[str, Any]:
        """Load and parse a YAML file as a dictionary."""
        filepath = self.data_dir / filename
        if not filepath.exists():
            print(f"Warning: {filepath} not found, skipping...")
            return {}
        
        with open(filepath, 'r') as f:
            return yaml.safe_load(f) or {}
    
    def load_all_data(self):
        """Load all NetBox YAML data files."""
        print("Loading NetBox data files (YAML format)...")
        self.devices = self.load_yaml_file("devices.yaml")
        self.sites = self.load_yaml_file("sites.yaml")
        self.ip_addresses = self.load_yaml_file("ip_addresses.yaml")
        self.interfaces = self.load_yaml_file("interfaces.yaml")
        self.firewall_rules = self.load_yaml_dict("firewalld_rules.yaml")
        
        print(f"Loaded {len(self.devices)} devices, {len(self.sites)} sites, "
              f"{len(self.ip_addresses)} IP addresses, {len(self.interfaces)} interfaces, "
              f"{len(self.firewall_rules)} firewall rule sets")
    
    def get_device_ip(self, device_id: int) -> str:
        """Get the primary IP address for a device."""
        # Find primary IP for device
        for ip in self.ip_addresses:
            if ip.get('assigned_object_id') == device_id:
                return ip.get('address', '').split('/')[0]  # Remove CIDR notation
        
        # Fallback: find any IP for device interfaces
        for interface in self.interfaces:
            if interface.get('device', {}).get('id') == device_id:
                interface_id = interface.get('id')
                for ip in self.ip_addresses:
                    if ip.get('assigned_object_id') == interface_id:
                        return ip.get('address', '').split('/')[0]
        
        return "unknown"
    
    def get_device_site(self, device: Dict[str, Any]) -> str:
        """Get the site name for a device."""
        site = device.get('site', {})
        return site.get('name', 'unknown') if isinstance(site, dict) else 'unknown'
    
    def get_device_role(self, device: Dict[str, Any]) -> str:
        """Get the device role."""
        role = device.get('device_role', {})
        return role.get('name', 'unknown') if isinstance(role, dict) else 'unknown'
    
    def build_inventory(self) -> Dict[str, Any]:
        """Build Ansible inventory structure from NetBox data."""
        inventory = {
            'all': {
                'children': {}
            }
        }
        
        # Group devices by role
        role_groups = {}
        site_groups = {}
        
        for device in self.devices:
            device_name = device.get('name', 'unknown')
            device_role = self.get_device_role(device)
            site_name = self.get_device_site(device)
            device_ip = self.get_device_ip(device.get('id'))
            
            # Device variables
            device_vars = {
                'ansible_host': device_ip,
                'netbox_device_id': device.get('id'),
                'device_type': device.get('device_type', {}).get('model', 'unknown') if isinstance(device.get('device_type'), dict) else 'unknown',
                'site': site_name,
                'role': device_role,
                'status': device.get('status', {}).get('value', 'active') if isinstance(device.get('status'), dict) else 'active',
            }
            
            # Add platform-specific variables based on role
            if 'web' in device_role.lower() or 'app' in device_role.lower():
                device_vars['http_port'] = 80
                device_vars['https_port'] = 443
            elif 'database' in device_role.lower() or 'db' in device_role.lower():
                if 'postgres' in device_role.lower():
                    device_vars['db_port'] = 5432
                    device_vars['db_type'] = 'postgresql'
                else:
                    device_vars['db_port'] = 3306
                    device_vars['db_type'] = 'mysql'
            elif 'zabbix' in device_role.lower() or 'monitoring' in device_role.lower():
                device_vars['zabbix_port'] = 10051
                device_vars['zabbix_web_port'] = 80
            elif 'management' in device_role.lower():
                device_vars['mgmt_port'] = 22
            
            # Add firewall rules if they exist for this device
            device_name_lower = device_name.replace('-', '_')
            if device_name_lower in self.firewall_rules:
                device_vars['firewalld_rules'] = self.firewall_rules[device_name_lower]
            
            # Group by role
            if device_role not in role_groups:
                role_groups[device_role] = {'hosts': {}, 'vars': {}}
            
            role_groups[device_role]['hosts'][device_name] = device_vars
            
            # Group by site
            if site_name not in site_groups:
                site_groups[site_name] = {'hosts': {}}
            
            site_groups[site_name]['hosts'][device_name] = device_vars
        
        # Add role-based groups
        for role, group_data in role_groups.items():
            inventory['all']['children'][role] = group_data
        
        # Add site-based groups
        for site, group_data in site_groups.items():
            inventory['all']['children'][f'site_{site}'] = group_data
        
        # Create logical groupings
        inventory['all']['children']['application_servers'] = {
            'hosts': {},
            'children': {}
        }
        
        inventory['all']['children']['database_servers'] = {
            'hosts': {},
            'children': {}
        }
        
        inventory['all']['children']['monitoring_servers'] = {
            'hosts': {},
            'children': {}
        }
        
        # Populate logical groups
        for role, group_data in role_groups.items():
            role_lower = role.lower()
            if 'web' in role_lower or 'app' in role_lower:
                inventory['all']['children']['application_servers']['children'][role] = group_data
            elif 'database' in role_lower or 'db' in role_lower:
                inventory['all']['children']['database_servers']['children'][role] = group_data
            elif 'zabbix' in role_lower or 'monitoring' in role_lower:
                inventory['all']['children']['monitoring_servers']['children'][role] = group_data
        
        # Add group variables
        inventory['all']['vars'] = {
            'ansible_user': 'ansible',
            'ansible_ssh_common_args': '-o StrictHostKeyChecking=no',
            'environment': 'test'
        }
        
        return inventory
    
    def generate_inventory(self):
        """Generate Ansible inventory YAML file."""
        print("Generating Ansible inventory...")
        
        inventory = self.build_inventory()
        
        output_file = self.output_dir / "hosts.yml"
        
        with open(output_file, 'w') as f:
            yaml.dump(inventory, f, default_flow_style=False, sort_keys=False, indent=2, allow_unicode=True)
        
        print(f"Inventory generated: {output_file}")
        return output_file
    
    def run(self):
        """Main execution method."""
        self.load_all_data()
        if not self.devices:
            print("Error: No devices found. Please ensure devices.yaml exists.")
            return
        
        self.generate_inventory()
        print("\nAnsible inventory generation complete!")


def main():
    """Entry point for the application."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Convert NetBox YAML data to Ansible inventory'
    )
    parser.add_argument(
        '--data-dir',
        default='netbox_data',
        help='Directory containing NetBox YAML files (default: netbox_data)'
    )
    parser.add_argument(
        '--output-dir',
        default='ansible_inventory',
        help='Output directory for Ansible inventory (default: ansible_inventory)'
    )
    
    args = parser.parse_args()
    
    converter = NetBoxToAnsible(data_dir=args.data_dir, output_dir=args.output_dir)
    converter.run()


if __name__ == '__main__':
    main()
