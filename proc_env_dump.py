#!/usr/bin/env python3
"""
proc-env-dump: Quick dump of process environment variables for debugging.
"""

import os
import sys
import json
import argparse
from datetime import datetime
from pathlib import Path


def get_env_vars():
    """Retrieve all environment variables as a sorted dictionary."""
    return dict(sorted(os.environ.items()))


def filter_env_vars(env_vars, include_patterns=None, exclude_patterns=None):
    """Filter environment variables based on include/exclude patterns."""
    filtered = {}
    
    for key, value in env_vars.items():
        if exclude_patterns:
            excluded = False
            for pattern in exclude_patterns:
                if pattern.lower() in key.lower():
                    excluded = True
                    break
            if excluded:
                continue
        
        if include_patterns:
            included = False
            for pattern in include_patterns:
                if pattern.lower() in key.lower():
                    included = True
                    break
            if not included:
                continue
        
        filtered[key] = value
    
    return filtered


def mask_sensitive_vars(env_vars, sensitive_keywords=None):
    """Mask values of potentially sensitive environment variables."""
    if sensitive_keywords is None:
        sensitive_keywords = [
            'password', 'passwd', 'secret', 'token', 'key', 'api_key',
            'apikey', 'auth', 'credential', 'private', 'access'
        ]
    
    masked = {}
    for key, value in env_vars.items():
        is_sensitive = False
        for keyword in sensitive_keywords:
            if keyword.lower() in key.lower():
                is_sensitive = True
                break
        
        if is_sensitive:
            if len(value) <= 4:
                masked[key] = '*' * len(value)
            else:
                masked[key] = value[:2] + '*' * (len(value) - 4) + value[-2:]
        else:
            masked[key] = value
    
    return masked


def format_as_table(env_vars, max_value_length=60):
    """Format environment variables as a readable table."""
    if not env_vars:
        return "No environment variables found."
    
    max_key_len = max(len(key) for key in env_vars)
    max_key_len = min(max_key_len, 40)
    
    separator = '+' + '-' * (max_key_len + 2) + '+' + '-' * (max_value_length + 2) + '+'
    header = f'| {"Variable":<{max_key_len}} | {"Value":<{max_value_length}} |'
    
    lines = [separator, header, separator]
    
    for key, value in env_vars.items():
        display_key = key[:max_key_len]
        if len(value) > max_value_length:
            display_value = value[:max_value_length - 3] + '...'
        else:
            display_value = value
        lines.append(f'| {display_key:<{max_key_len}} | {display_value:<{max_value_length}} |')
    
    lines.append(separator)
    return '\n'.join(lines)


def format_as_json(env_vars):
    """Format environment variables as JSON."""
    return json.dumps(env_vars, indent=2, ensure_ascii=False)


def format_as_export(env_vars):
    """Format environment variables as shell export statements."""
    lines = []
    for key, value in env_vars.items():
        escaped_value = value.replace('\\', '\\\\').replace('"', '\\"').replace('$', '\\$')
        lines.append(f'export {key}="{escaped_value}"')
    return '\n'.join(lines)


def write_to_file(content, output_path, append=False):
    """Write content to a file, optionally appending."""
    mode = 'a' if append else 'w'
    with open(output_path, mode, encoding='utf-8') as f:
        f.write(content)
        if not content.endswith('\n'):
            f.write('\n')


def get_process_info():
    """Get basic process information."""
    info = {
        'pid': os.getpid(),
        'ppid': os.getppid(),
        'cwd': os.getcwd(),
        'timestamp': datetime.now().isoformat(),
    }
    return info


def build_header(process_info):
    """Build a header section with process information."""
    lines = [
        "=" * 60,
        "PROCESS ENVIRONMENT DUMP",
        "=" * 60,
        f"PID:       {process_info['pid']}",
        f"PPID:      {process_info['ppid']}",
        f"CWD:       {process_info['cwd']}",
        f"Timestamp: {process_info['timestamp']}",
        "=" * 60,
        "",
    ]
    return '\n'.join(lines)


def count_by_prefix(env_vars):
    """Count environment variables by common prefixes."""
    prefixes = {}
    for key in env_vars.keys():
        if '_' in key:
            prefix = key.split('_')[0]
        else:
            prefix = key
        
        prefixes[prefix] = prefixes.get(prefix, 0) + 1
    
    sorted_prefixes = sorted(prefixes.items(), key=lambda x: x[1], reverse=True)
    return sorted_prefixes[:15]


def print_summary(env_vars, process_info):
    """Print a summary of the environment dump."""
    print(f"\n[Summary]")
    print(f"  Total variables: {len(env_vars)}")
    print(f"  Process PID:     {process_info['pid']}")
    print(f"  Process PPID:    {process_info['ppid']}")
    
    prefix_counts = count_by_prefix(env_vars)
    if prefix_counts:
        print(f"\n  Top variable prefixes:")
        for prefix, count in prefix_counts[:5]:
            print(f"    {prefix}: {count}")


def main():
    parser = argparse.ArgumentParser(
        description='Dump process environment variables for debugging.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          # Print all env vars as table
  %(prog)s -f json                  # Output as JSON
  %(prog)s -f export                # Output as shell exports
  %(prog)s -e PASSWORD,SECRET       # Exclude vars containing patterns
  %(prog)s -i PATH,HOME,USER        # Include only vars containing patterns
  %(prog)s -m                       # Mask sensitive values
  %(prog)s -o dump.txt              # Write to file
        """
    )
    
    parser.add_argument(
        '-f', '--format',
        choices=['table', 'json', 'export'],
        default='table',
        help='Output format (default: table)'
    )
    
    parser.add_argument(
        '-o', '--output',
        help='Write output to file instead of stdout'
    )
    
    parser.add_argument(
        '-a', '--append',
        action='store_true',
        help='Append to output file instead of overwriting'
    )
    
    parser.add_argument(
        '-e', '--exclude',
        help='Comma-separated patterns to exclude from output'
    )
    
    parser.add_argument(
        '-i', '--include',
        help='Comma-separated patterns to include in output'
    )
    
    parser.add_argument(
        '-m', '--mask',
        action='store_true',
        help='Mask potentially sensitive variable values'
    )
    
    parser.add_argument(
        '-q', '--quiet',
        action='store_true',
        help='Suppress summary output'
    )
    
    parser.add_argument(
        '--no-header',
        action='store_true',
        help='Skip the header section'
    )
    
    args = parser.parse_args()
    
    process_info = get_process_info()
    env_vars = get_env_vars()
    
    include_patterns = None
    if args.include:
        include_patterns = [p.strip() for p in args.include.split(',')]
    
    exclude_patterns = None
    if args.exclude:
        exclude_patterns = [p.strip() for p in args.exclude.split(',')]
    
    env_vars = filter_env_vars(env_vars, include_patterns, exclude_patterns)
    
    if args.mask:
        env_vars = mask_sensitive_vars(env_vars)
    
    output_parts = []
    
    if not args.no_header:
        output_parts.append(build_header(process_info))
    
    if args.format == 'table':
        output_parts.append(format_as_table(env_vars))
    elif args.format == 'json':
        output_parts.append(format_as_json(env_vars))
    elif args.format == 'export':
        output_parts.append(format_as_export(env_vars))
    
    final_output = '\n'.join(output_parts)
    
    if args.output:
        output_path = Path(args.output).expanduser().resolve()
        write_to_file(final_output, str(output_path), args.append)
        if not args.quiet:
            action = "Appended to" if args.append else "Written to"
            print(f"{action} {output_path}")
    else:
        print(final_output)
    
    if not args.quiet:
        print_summary(env_vars, process_info)
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
