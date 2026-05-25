#!/usr/bin/env python3
import sys
import json

sys.path.insert(0, '.')

from backend.scanners.launch_agents_scanner import LaunchAgentsScanner
from backend.scanners.launch_daemons_scanner import LaunchDaemonsScanner
from backend.scanners.login_items_scanner import LoginItemsScanner
from backend.scanners.helper_tools_scanner import HelperToolsScanner

print('Testing LaunchAgents Scanner...')
scanner1 = LaunchAgentsScanner()
items1 = scanner1.scan()
print(f'LaunchAgents: {len(items1)} found')

print('\nTesting LaunchDaemons Scanner...')
scanner2 = LaunchDaemonsScanner()
items2 = scanner2.scan()
print(f'LaunchDaemons: {len(items2)} found')

print('\nTesting Login Items Scanner...')
scanner3 = LoginItemsScanner()
items3 = scanner3.scan()
print(f'Login Items: {len(items3)} found')

print('\nTesting Helper Tools Scanner...')
scanner4 = HelperToolsScanner()
items4 = scanner4.scan()
print(f'Helper Tools: {len(items4)} found')

total = len(items1) + len(items2) + len(items3) + len(items4)
print(f'\nTotal items found: {total}')

if items1:
    print('\nSample LaunchAgent data:')
    item = items1[0]
    print(f'  Name: {item.name}')
    print(f'  Type: {item.type_display}')
    print(f'  Enabled: {item.enabled}')
    print(f'  Running: {item.running}')
    print(f'  CPU: {item.cpu_percent}%')
    print(f'  Memory: {item.memory_mb} MB')
    
    print('\nSample to_dict output:')
    print(json.dumps(item.to_dict(), indent=2, ensure_ascii=False))
