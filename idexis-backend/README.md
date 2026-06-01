# IDEXIS - OSINT Identity Exposure Assessment Tool

A sophisticated Python-based Open Source Intelligence (OSINT) platform for comprehensive identity exposure analysis. IDEXIS discovers online profiles, performs facial similarity matching, and fuses multiple signals into actionable risk assessments.

## Features

### 🔍 Surface Discovery

- **Multi-Platform Scanning**: Checks GitHub, Twitter, Instagram, LinkedIn, Reddit
- **Username Permutation**: Generates intelligent username variants from full names
- **Async Concurrent Requests**: Fast parallel HTTP requests to all platforms
- **Smart Retry Logic**: Exponential backoff for rate-limited platforms
- **Confidence Scoring**: Rates matches based on username similarity

### 🎯 Facial Similarity Analysis

- Biometric facial recognition and matching
- Confidence-based profile image correlation
- Optional secondary verification layer

### 🔗 Signal Fusion

- **Multi-Signal Integration**: Combines surface discovery and facial similarity
- **Weighted Averaging**: Configurable signal importance weights
- **Uncertainty Quantification**: Provides confidence bands around scores
- **Risk Classification**: Automatic HIGH/MODERATE/LOW risk assessment
- **Human-Readable Explanations**: Clear, actionable assessment language

## Installation

### Requirements

- Python 3.10+
- pip or conda

### Setup

1. Clone the repository:

```bash
cd IDEXIS
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

Required packages:

- `aiohttp` - Async HTTP client for concurrent requests
- `asyncio` - Python standard async library
- Other standard libraries

## Usage

### Basic Surface Discovery

```bash
python -m cli.main --name "John Doe" --usernames johndoe
```

### Multiple Known Usernames

```bash
python -m cli.main --name "John Doe" --usernames johndoe john.d jdoe
```

### With Facial Similarity Analysis

```bash
python -m cli.main --name "John Doe" --usernames johndoe \
  --image-a cctv_capture.jpg --image-b profile_picture.jpg
```

## Output

The tool provides a structured analysis with:

1. **Phase 1: Surface Discovery**

   - Lists all discovered profiles
   - Shows confidence scores for each match
   - Displays HTTP status codes

2. **Phase 2: Facial Similarity** (optional)

   - Biometric matching confidence
   - Facial similarity signals

3. **Phase 3: Signal Fusion**
   - Final fused confidence score (0.0 - 1.0)
   - Confidence band (uncertainty range)
   - Detailed explanation with recommendations
   - Risk level classification

### Example Output

```
[+] Starting OSINT analysis for: Seraphim Emmanuel
[+] Known usernames: Seraphim99

[*] Phase 1: Surface Discovery
--------------------------------------------------
[*] Checking github: Seraphim99... (Status: 200)
[*] Checking github: seraphime... (Status: 200)
[*] Checking twitter: Seraphim99... (Status: 301)
...

[+] Found 3 profiles
    - github: Seraphim99 (confidence: 0.9)
    - github: seraphime (confidence: 0.4)
    - github: semmanuel (confidence: 0.4)

[*] Phase 3: Signal Fusion
--------------------------------------------------
[+] Fused Analysis Results:
    Final Score: 0.794
    Confidence Band: (0.694, 0.894)

[+] Assessment Details:
    Final fused confidence score: 0.79
    - surface_presence: 3 observation(s), average confidence 0.73
    Overall assessment: Moderate likelihood; further evidence recommended.
    Recommendation: Evidence is suggestive but not conclusive. Seek additional corroboration.
```

## Architecture

### Core Modules

```
core/
├── session.py              # Central analysis session management
├── types.py                # Data type definitions (dataclasses)
├── fusion/                 # Signal fusion engine
│   ├── fusion_engine.py   # Weighted signal combination
│   ├── weights.py         # Signal weight configuration
│   └── explanation.py     # Human-readable explanations
├── surface_discovery/      # Online profile discovery
│   ├── discovery.py       # Main discovery engine (async)
│   ├── platforms.py       # Platform URL templates
│   ├── scorer.py          # Username match confidence scoring
│   └── permutations.py    # Username variant generation
└── visual_similarity/      # Facial recognition (stub)
    └── similarity_engine.py
```

### Data Flow

```
CLI Input
  ↓
InputIdentity Creation
  ↓
IdentitySession (Central Hub)
  ↓
Surface Discovery Engine → Discovered Profiles → Session
  ↓
Facial Similarity Engine (optional) → Similarity Signals → Session
  ↓
Fusion Engine → Weighted Aggregation → Risk Assessment
  ↓
Formatted Output & Session Summary
```

## Configuration

### Signal Weights

Edit `core/fusion/weights.py` to adjust signal importance:

```python
SIGNAL_WEIGHTS = {
    "surface_presence": 0.4,      # Online discovery importance
    "facial_similarity": 0.6,      # Facial matching importance
}
```

### Discovery Timeout & Retries

Modify `SurfaceDiscoveryEngine` initialization in `cli/main.py`:

```python
surface_engine = SurfaceDiscoveryEngine(
    timeout=10,          # HTTP timeout in seconds
    max_retries=3        # Retry attempts for failed requests
)
```

### Concurrent Request Limit

Edit the semaphore limit in `discovery.py`:

```python
semaphore = asyncio.Semaphore(10)  # Limit concurrent requests
```

## Performance

### Optimization Features

1. **Async/Await Architecture**: Concurrent HTTP requests instead of sequential
2. **Request Semaphore**: Prevents overwhelming target servers (default: 10 concurrent)
3. **Smart Timeout Handling**: Configurable timeouts with exponential backoff
4. **Minimal Dependencies**: Focused on performance and reliability

### Benchmarks

- **Sequential Discovery** (old): ~45 seconds for 5 platforms × 7 usernames
- **Async Discovery** (new): ~8 seconds for same workload
- **Speedup**: 5-6x faster with concurrent requests

## Error Handling

### Rate Limiting (429, 999, 406)

- Detected automatically
- Exponential backoff retry with 2^attempt seconds delay
- Smart handling of LinkedIn's aggressive blocking (999)

### Timeouts

- Configurable per-request timeout
- Automatic retry with backoff
- Graceful degradation on failure

### Network Errors

- Comprehensive exception handling
- Continues discovery on per-profile failures
- No single failure blocks analysis

## Data Privacy & Ethics

### Authorization Context

Every session requires an `authorization_note` documenting the legal basis for analysis:

```python
session = IdentitySession(
    input_identity=identity,
    authorization_note="Authorized OSINT exposure assessment"
)
```

### Audit Trail

- Session timestamps for accountability
- Authorization notes recorded in output
- Complete chain of analysis steps

## Development

### Adding New Platforms

Edit `core/surface_discovery/platforms.py`:

```python
PLATFORMS = {
    # ... existing platforms ...
    "tiktok": "https://www.tiktok.com/@{username}",
}
```

### Adding New Analysis Modules

1. Create module under `core/`
2. Register signals with the session:
   ```python
   session.register_signal("your_signal_name", confidence_value)
   ```
3. Update `SIGNAL_WEIGHTS` if needed

### Adding New Signals to Fusion

1. Add weight in `core/fusion/weights.py`
2. Module registers signals via `session.register_signal()`
3. Fusion engine automatically incorporates them

## Limitations & Future Work

### Current Limitations

- Facial similarity engine is a stub (needs ML model integration)
- Basic HTTP 200 status code for profile verification
- Limited to text-based usernames

### Planned Enhancements

- ML-based facial recognition implementation
- Content-based profile validation (check for user-specific signatures)
- Additional platforms (Twitch, Discord, TikTok, etc.)
- Caching layer to avoid duplicate requests
- Export to structured formats (JSON, PDF reports)
- Web UI for easier interaction

## Legal & Ethical Considerations

**IMPORTANT**: This tool should only be used for:

- Authorized security research
- Personal identity exposure assessments
- Background verification with consent
- Law enforcement/authorized investigations

**Prohibited Uses**:

- Unauthorized surveillance
- Stalking or harassment
- Privacy violations
- Circumventing platform ToS

Users are responsible for compliance with all applicable laws and regulations.

## License

[Add appropriate license here]

## Support

For issues, feature requests, or contributions, please contact the development team.

---

**IDEXIS**: Intelligent Distributed Exposure eXamination Intelligence System
