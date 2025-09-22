# comfyui-otoySKW-systemmetrics
# charlie/otoy

a comfyui extension that provides rest api endpoints for monitoring system resources including cpu usage, gpu metrics, memory consumption and disk space.

## overview

this extension adds comprehensive system monitoring capabilities to comfyui through direct rest api endpoints. it supports nvidia gpu monitoring, multi-core cpu tracking, memory statistics and disk space reporting across all mounted drives.

the extension integrates directly with the comfyui server and provides real-time metrics without requiring external dependencies or wrapper services.

## installation

create the extension directory in your comfyui installation:

```
mkdir -p ComfyUI/custom_nodes/ComfyUI-otoySKW-SystemMetrics
```

copy the extension files to this directory:

```
ComfyUI/custom_nodes/ComfyUI-otoySKW-SystemMetrics/
├── __init__.py
├── requirements.txt
└── pyproject.toml
```

install the required python packages:

```
cd ComfyUI/custom_nodes/ComfyUI-otoySKW-SystemMetrics
pip install -r requirements.txt
```

restart comfyui to load the extension.

## dependencies

the extension requires two python packages:

**psutil** - provides cross-platform system and process utilities for cpu, memory and disk monitoring

**nvidia-ml-py** - official nvidia management library for gpu monitoring, temperature readings and vram statistics

## api endpoints

the extension provides six rest endpoints accessible via http get requests:

### system information

```
GET /api/system/info
```

returns extension information, supported metrics and nvidia gpu support status.

### cpu metrics

```
GET /api/system/cpu
```

provides cpu utilisation percentages, core counts, frequency information and load averages. includes per-core usage statistics and current operating frequencies.

### gpu metrics

```
GET /api/system/gpu
```

returns gpu utilisation, temperature readings, vram usage, power consumption and clock speeds. supports multiple nvidia gpus with individual metrics for each device.

### memory statistics

```
GET /api/system/memory
```

reports virtual memory usage including total, used, free and available memory. also provides swap memory statistics where applicable.

### disk space monitoring

```
GET /api/system/disk
```

lists all mounted drives with total, used and free space in gigabytes. includes usage percentages and filesystem information.

### combined metrics

```
GET /api/system/all
```

returns all system metrics in a single response including cpu, gpu, memory, disk and basic system information.

## response format

all endpoints return json responses with consistent structure:

```json
{
  "status": "success",
  "timestamp": "2025-01-20T15:30:45.123456",
  "data": {
    // metric-specific data
  }
}
```

## gpu support

nvidia gpu monitoring requires the nvidia-ml-py package and compatible drivers. the extension automatically detects gpu availability and provides appropriate fallback responses when gpu monitoring is unavailable.

amd and intel gpu monitoring is not currently supported.

## caching behaviour

the extension implements response caching with a 500 millisecond duration to prevent excessive system calls during rapid requests. cached responses ensure consistent performance whilst maintaining reasonable update frequencies.

## remote access

all endpoints include cors headers enabling remote access from web applications and external monitoring systems. the api accepts requests from any origin by default.

## error handling

the extension provides graceful error handling for unavailable hardware, permission issues and system access problems. error responses include descriptive messages and suggested solutions.

## performance impact

system monitoring operations are optimised to minimise performance impact on comfyui workflows. cpu measurements use brief sampling intervals and gpu queries utilise efficient nvidia apis.

## compatibility

the extension supports windows, linux and macos operating systems. gpu monitoring functionality is limited to nvidia hardware with cuda drivers installed.

## troubleshooting

**gpu metrics unavailable**: ensure nvidia drivers are installed and the nvidia-ml-py package is correctly installed via pip.

**permission errors**: verify comfyui has appropriate system access permissions, particularly on linux systems.

**connection refused**: confirm comfyui is running and accessible on the configured port (default 8188).

**missing metrics**: check the comfyui console output for error messages during extension initialisation.

## testing

verify the extension is working correctly by accessing the info endpoint:

```
curl http://localhost:8188/api/system/info
```

test individual metric endpoints to confirm functionality:

```
curl http://localhost:8188/api/system/cpu
curl http://localhost:8188/api/system/gpu
```

## version

current version: 1.0.0

## licence

this extension is provided as-is for use with comfyui installations. no warranty is provided regarding accuracy of system metrics or compatibility with specific hardware configurations.
