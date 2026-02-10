# Mini-Cloudflare Proof-of-Work Challenge

A Flask application implementing proof-of-work verification. Browser solves SHA-256 puzzle, server verifies once.

## Architecture

```
GET  /                 → Landing page
GET  /challenge        → PoW solver (browser-side)
POST /solve            → Server verification
GET  /protected        → Protected resource after PoW
```

## How It Works

1. User visits `/challenge`
2. Browser solves PoW: finds X where SHA256(BASE + X) starts with N zeros
3. Browser sends X to `/solve`
4. Server recalculates hash, verifies validity (never trusts client)
5. Server redirects to `/protected` with proof token

## Key Security Properties

- **Stateless**: No sessions, cookies, database, or cache
- **Server Verify**: Server always recalculates from scratch
- **Asymmetric Cost**: Client O(2^difficulty), Server O(1)
- **Deterministic**: Same hash for same input always

## Installation

```bash
pip install -r requirements.txt
python app.py
```

Visit http://localhost:5000

## Parameters

- BASE: "mini-cloudflare-2026"
- DIFFICULTY: 5 (requires 5 leading hex zeros)
- Average iterations: ~1,048,576

You can override parameters with environment variables:

- BASE
- POW_DIFFICULTY

Example (PowerShell):

```
$env:POW_DIFFICULTY = "6"
$env:FLASK_DEBUG = "1"
python app.py
```

Note: Changing `DIFFICULTY` in code or env requires restarting the server unless auto-reload is enabled (FLASK_DEBUG=1).

## Testing

```bash
python test_pow.py
```

Expected: X found in 0.2-0.5 seconds on modern hardware
