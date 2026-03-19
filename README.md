# proc-env-dump

Quick dump of process environment variables for debugging. Because sometimes you just need to see what the hell is in your environment.

## Why

I keep forgetting what env vars are set in different contexts. Is it `DATABASE_URL` or `DB_URL`? Did I actually export that API key or just think about it? This script dumps everything so I can stop guessing.

## Usage

```bash
# Basic table output
python proc_env_dump.py

# JSON format (great for piping to jq)
python proc_env_dump.py -f json

# Shell export format (source it elsewhere)
python proc_env_dump.py -f export > sourced_vars.sh

# Filter out sensitive stuff
python proc_env_dump.py -e password,secret,token

# Only show specific vars
python proc_env_dump.py -i PATH,HOME,USER

# Mask sensitive values (shows first/last 2 chars)
python proc_env_dump.py -m

# Save to file
python proc_env_dump.py -o env_dump.txt

# Combine options
python proc_env_dump.py -f json -m -e password -o dump.json
```

## Output Formats

- **table** - Readable ASCII table, good for terminal viewing
- **json** - Structured data, pipe to `jq` for filtering
- **export** - Shell export statements, sourceable in other scripts

## Features

- Filters by include/exclude patterns (case-insensitive substring match)
- Masks sensitive values (passwords, tokens, keys, etc.)
- Shows process info (PID, PPID, cwd, timestamp)
- Summary with variable count and top prefixes
- Append mode for building up dumps over time

## Installation

No dependencies beyond Python 3.6+. Just clone and run:

```bash
python proc_env_dump.py --help
```

Or make it executable and stick it in your PATH:

```bash
chmod +x proc_env_dump.py
cp proc_env_dump.py ~/bin/proc-env-dump
```

## Examples

Debug why a script isn't picking up env vars:

```bash
python proc_env_dump.py -i MY_APP > before.txt
# run the thing that should set vars
python proc_env_dump.py -i MY_APP > after.txt
diff before.txt after.txt
```

Check what's actually exported in your shell vs what a subprocess sees:

```bash
python proc_env_dump.py -f json | jq 'keys'
```

Safe dump for sharing (masks sensitive stuff):

```bash
python proc_env_dump.py -m -e password,secret,token,key,auth
```

## Notes

- Patterns are substring matches, not regex
- Masking shows first 2 and last 2 characters for context
- Header includes timestamp so you know when you took the snapshot
- Empty output after filtering means nothing matched your criteria
