#!/usr/bin/env python3
"""
Manage AWS WAF IP Set - add, remove, or list blocked IPs
"""

import boto3
import sys
import argparse
from typing import List


class WAFManager:
    def __init__(self, ip_set_name: str, ip_set_id: str, scope: str = 'REGIONAL'):
        self.wafv2 = boto3.client('wafv2')
        self.ip_set_name = ip_set_name
        self.ip_set_id = ip_set_id
        self.scope = scope
    
    def get_ip_set(self):
        """Get current IP set"""
        try:
            response = self.wafv2.get_ip_set(
                Name=self.ip_set_name,
                Scope=self.scope,
                Id=self.ip_set_id
            )
            return response['IPSet'], response['LockToken']
        except Exception as e:
            print(f"❌ Error getting IP set: {e}")
            return None, None
    
    def list_ips(self):
        """List all blocked IPs"""
        ip_set, _ = self.get_ip_set()
        
        if not ip_set:
            return
        
        addresses = ip_set.get('Addresses', [])
        
        print(f"\n🔒 WAF IP Set: {self.ip_set_name}")
        print(f"   Scope: {self.scope}")
        print(f"   ID: {self.ip_set_id}")
        print(f"\n   Total Blocked IPs: {len(addresses)}\n")
        
        if addresses:
            print("   Blocked IP Addresses:")
            for ip in sorted(addresses):
                print(f"   • {ip}")
        else:
            print("   ✅ No IPs currently blocked")
        
        print()
    
    def add_ip(self, ip_address: str):
        """Add IP to blocklist"""
        # Format IP with CIDR if not present
        if '/' not in ip_address:
            if ':' in ip_address:
                ip_address = f"{ip_address}/128"  # IPv6
            else:
                ip_address = f"{ip_address}/32"   # IPv4
        
        ip_set, lock_token = self.get_ip_set()
        
        if not ip_set:
            return False
        
        addresses = ip_set.get('Addresses', [])
        
        if ip_address in addresses:
            print(f"ℹ️  IP {ip_address} is already blocked")
            return True
        
        # Add new IP
        addresses.append(ip_address)
        
        try:
            self.wafv2.update_ip_set(
                Name=self.ip_set_name,
                Scope=self.scope,
                Id=self.ip_set_id,
                Addresses=addresses,
                LockToken=lock_token
            )
            print(f"✅ Successfully added {ip_address} to blocklist")
            return True
        except Exception as e:
            print(f"❌ Error adding IP: {e}")
            return False
    
    def remove_ip(self, ip_address: str):
        """Remove IP from blocklist"""
        # Format IP with CIDR if not present
        if '/' not in ip_address:
            if ':' in ip_address:
                ip_address = f"{ip_address}/128"  # IPv6
            else:
                ip_address = f"{ip_address}/32"   # IPv4
        
        ip_set, lock_token = self.get_ip_set()
        
        if not ip_set:
            return False
        
        addresses = ip_set.get('Addresses', [])
        
        if ip_address not in addresses:
            print(f"ℹ️  IP {ip_address} is not in blocklist")
            return True
        
        # Remove IP
        addresses.remove(ip_address)
        
        try:
            self.wafv2.update_ip_set(
                Name=self.ip_set_name,
                Scope=self.scope,
                Id=self.ip_set_id,
                Addresses=addresses,
                LockToken=lock_token
            )
            print(f"✅ Successfully removed {ip_address} from blocklist")
            return True
        except Exception as e:
            print(f"❌ Error removing IP: {e}")
            return False
    
    def clear_all(self, confirm: bool = False):
        """Clear all IPs from blocklist"""
        if not confirm:
            print("⚠️  WARNING: This will remove ALL blocked IPs!")
            response = input("Type 'yes' to confirm: ")
            if response.lower() != 'yes':
                print("Cancelled")
                return False
        
        ip_set, lock_token = self.get_ip_set()
        
        if not ip_set:
            return False
        
        try:
            self.wafv2.update_ip_set(
                Name=self.ip_set_name,
                Scope=self.scope,
                Id=self.ip_set_id,
                Addresses=[],
                LockToken=lock_token
            )
            print("✅ Successfully cleared all IPs from blocklist")
            return True
        except Exception as e:
            print(f"❌ Error clearing IPs: {e}")
            return False


def main():
    parser = argparse.ArgumentParser(
        description='Manage AWS WAF IP Set for honeytoken system'
    )
    parser.add_argument('--name', required=True, help='WAF IP Set name')
    parser.add_argument('--id', required=True, help='WAF IP Set ID')
    parser.add_argument('--scope', default='REGIONAL', choices=['REGIONAL', 'CLOUDFRONT'],
                       help='WAF scope (default: REGIONAL)')
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # List command
    subparsers.add_parser('list', help='List all blocked IPs')
    
    # Add command
    add_parser = subparsers.add_parser('add', help='Add IP to blocklist')
    add_parser.add_argument('ip', help='IP address to add')
    
    # Remove command
    remove_parser = subparsers.add_parser('remove', help='Remove IP from blocklist')
    remove_parser.add_argument('ip', help='IP address to remove')
    
    # Clear command
    clear_parser = subparsers.add_parser('clear', help='Clear all IPs from blocklist')
    clear_parser.add_argument('--confirm', action='store_true',
                            help='Skip confirmation prompt')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Create WAF manager
    waf = WAFManager(args.name, args.id, args.scope)
    
    # Execute command
    if args.command == 'list':
        waf.list_ips()
    elif args.command == 'add':
        waf.add_ip(args.ip)
    elif args.command == 'remove':
        waf.remove_ip(args.ip)
    elif args.command == 'clear':
        waf.clear_all(args.confirm)


if __name__ == "__main__":
    main()
