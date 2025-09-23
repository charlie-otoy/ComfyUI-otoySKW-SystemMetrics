"""
ComfyUI-otoySKW-SystemMetrics
charlie/otoy


Endpoints:
- GET /api/system/cpu - CPU metrics
- GET /api/system/gpu - GPU metrics  
- GET /api/system/memory - Memory metrics
- GET /api/system/disk - Disk space metrics
- GET /api/system/all - All metrics combined
"""

import psutil
import json
import time
import threading
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging

# GPU monitoring with fallbacks
try:
    import pynvml
    NVIDIA_AVAILABLE = True
    pynvml.nvmlInit()
except (ImportError, Exception):
    NVIDIA_AVAILABLE = False
    pynvml = None

# comfyui server integration
from server import PromptServer
from aiohttp import web
import aiohttp.web_response

logger = logging.getLogger(__name__)

class SystemMetricsAPI:
    def __init__(self):
        self.cache_duration = 0.5  # cache for 500ms to prevent spam
        self.last_update = 0
        self.cached_metrics = {}
        self._lock = threading.Lock()
        
        self.register_routes()
        logger.info("ComfyUI-otoySKW-SystemMetrics: registered")
        
    def register_routes(self):
        """register all API routes with ComfyUI server"""
        # Get PromptServer instance
        server = PromptServer.instance
        
        # helper function to add cors headers to responses
        def add_cors_headers(response):
            response.headers['Access-Control-Allow-Origin'] = '*'
            response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
            return response
        
        # cpu metrics endpoint
        @server.routes.get('/api/system/cpu')
        async def get_cpu_metrics(request):
            metrics = self.get_cpu_metrics()
            response = web.json_response({
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "data": metrics
            })
            return add_cors_headers(response)
            
        # gpu metrics endpoint
        @server.routes.get('/api/system/gpu')
        async def get_gpu_metrics(request):
            metrics = self.get_gpu_metrics()
            response = web.json_response({
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "data": metrics
            })
            return add_cors_headers(response)
            
        # memory metrics endpoint
        @server.routes.get('/api/system/memory')
        async def get_memory_metrics(request):
            metrics = self.get_memory_metrics()
            response = web.json_response({
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "data": metrics
            })
            return add_cors_headers(response)
            
        # disk metrics endpoint
        @server.routes.get('/api/system/disk')
        async def get_disk_metrics(request):
            metrics = self.get_disk_metrics()
            response = web.json_response({
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "data": metrics
            })
            return add_cors_headers(response)
            
        # all metrics combined
        @server.routes.get('/api/system/all')
        async def get_all_metrics(request):
            all_metrics = self.get_all_metrics()
            response = web.json_response({
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "data": all_metrics
            })
            return add_cors_headers(response)
            
        # api info endpoint
        @server.routes.get('/api/system/info')
        async def get_api_info(request):
            info = {
                "service": "ComfyUI-otoySKW-SystemMetrics API",
                "version": "1.0.0",
                "nvidia_support": NVIDIA_AVAILABLE,
                "endpoints": {
                    "/api/system/cpu": "cpu usage, cores, frequency",
                    "/api/system/gpu": "gpu usage, temperature, vram",
                    "/api/system/memory": "ram usage statistics",
                    "/api/system/disk": "disk space for all drives",
                    "/api/system/all": "all metrics combined",
                    "/api/system/info": "api information"
                }
            }
            response = web.json_response(info)
            return add_cors_headers(response)
        
        # options handler for cors preflight
        @server.routes.options('/api/system/{path:.*}')
        async def options_handler(request):
            response = web.Response()
            return add_cors_headers(response)
        
    def get_cached_or_fresh_metrics(self, metric_key: str, fetch_function):
        """get cached metrics or fetch fresh ones if cache expired"""
        current_time = time.time()
        
        with self._lock:
            if (current_time - self.last_update > self.cache_duration or 
                metric_key not in self.cached_metrics):
                try:
                    self.cached_metrics[metric_key] = fetch_function()
                    self.last_update = current_time
                except Exception as e:
                    logger.error(f"Error fetching {metric_key}: {e}")
                    return {"error": str(e)}
                    
            return self.cached_metrics.get(metric_key, {"error": "No data available"})
    
    def get_cpu_metrics(self) -> Dict[str, Any]:
        """get cpu usage and information"""
        def fetch_cpu():
            # get cpu usage with brief interval for accuracy
            cpu_percent = psutil.cpu_percent(interval=0.1)
            cpu_freq = psutil.cpu_freq()
            
            metrics = {
                "usage_percent": round(cpu_percent, 2),
                "core_count_physical": psutil.cpu_count(logical=False),
                "core_count_logical": psutil.cpu_count(logical=True),
                "per_core_usage": [round(x, 2) for x in psutil.cpu_percent(interval=0.1, percpu=True)]
            }
            
            # cpu temperature (if available)
            try:
                temperatures = psutil.sensors_temperatures()
                if temperatures:
                    cpu_temps = []
                    
                    # common cpu temperature sensor names
                    cpu_sensor_names = ['coretemp', 'k10temp', 'cpu_thermal', 'acpi']
                    
                    for sensor_name in cpu_sensor_names:
                        if sensor_name in temperatures:
                            for temp in temperatures[sensor_name]:
                                if 'core' in temp.label.lower() or 'package' in temp.label.lower() or 'cpu' in temp.label.lower():
                                    cpu_temps.append({
                                        "label": temp.label,
                                        "current": round(temp.current, 1),
                                        "high": round(temp.high, 1) if temp.high else None,
                                        "critical": round(temp.critical, 1) if temp.critical else None
                                    })
                    
                    if cpu_temps:
                        metrics["temperatures"] = cpu_temps
                        # add average temperature for convenience
                        avg_temp = sum(t["current"] for t in cpu_temps) / len(cpu_temps)
                        metrics["temperature_average_celsius"] = round(avg_temp, 1)
                    else:
                        # fallback: try to get any temperature sensor, but filter out invalid readings
                        all_temps = []
                        for sensor_group in temperatures.values():
                            for temp in sensor_group:
                                # filter out invalid temperature readings (below -100 or above 150)
                                if temp.current is not None and -100 <= temp.current <= 150:
                                    all_temps.append(temp.current)

                        if all_temps:
                            metrics["temperature_average_celsius"] = round(sum(all_temps) / len(all_temps), 1)
                            metrics["temperature_note"] = "estimated from available sensors"
                        else:
                            metrics["temperature_note"] = "no valid temperature sensors found"
                        
            except (AttributeError, OSError):
                # temperature sensors not available on this system
                metrics["temperature_note"] = "cpu temperature sensors not available"
            
            if cpu_freq:
                metrics.update({
                    "frequency_current_mhz": round(cpu_freq.current, 2),
                    "frequency_min_mhz": round(cpu_freq.min, 2) if cpu_freq.min else None,
                    "frequency_max_mhz": round(cpu_freq.max, 2) if cpu_freq.max else None
                })
                
            # load average (unix systems)
            if hasattr(psutil, 'getloadavg'):
                load_avg = psutil.getloadavg()
                metrics["load_average"] = {
                    "1_minute": round(load_avg[0], 2),
                    "5_minute": round(load_avg[1], 2),
                    "15_minute": round(load_avg[2], 2)
                }
                
            return metrics
            
        return self.get_cached_or_fresh_metrics("cpu", fetch_cpu)
    
    def get_gpu_metrics(self) -> Dict[str, Any]:
        """get gpu usage, temperature and vram information"""
        def fetch_gpu():
            gpus = []
            
            if NVIDIA_AVAILABLE:
                try:
                    device_count = pynvml.nvmlDeviceGetCount()
                    
                    for i in range(device_count):
                        handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                        
                        # basic info
                        name = pynvml.nvmlDeviceGetName(handle).decode('utf-8')
                        
                        # memory info
                        memory_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                        
                        # temperature
                        try:
                            temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                        except:
                            temp = None
                            
                        # utilisation
                        try:
                            util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                            gpu_util = util.gpu
                            memory_util = util.memory
                        except:
                            gpu_util = None
                            memory_util = None
                            
                        # power (if available)
                        try:
                            power = pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0  # convert to watts
                        except:
                            power = None
                            
                        # clock speeds
                        try:
                            graphics_clock = pynvml.nvmlDeviceGetClockInfo(handle, pynvml.NVML_CLOCK_GRAPHICS)
                            memory_clock = pynvml.nvmlDeviceGetClockInfo(handle, pynvml.NVML_CLOCK_MEM)
                        except:
                            graphics_clock = None
                            memory_clock = None
                        
                        gpu_info = {
                            "id": i,
                            "name": name,
                            "temperature_celsius": temp,
                            "usage_percent": gpu_util,
                            "memory_usage_percent": memory_util,
                            "memory_total_mb": memory_info.total // (1024 * 1024),
                            "memory_used_mb": memory_info.used // (1024 * 1024),
                            "memory_free_mb": memory_info.free // (1024 * 1024),
                            "power_usage_watts": round(power, 2) if power else None,
                            "clock_graphics_mhz": graphics_clock,
                            "clock_memory_mhz": memory_clock
                        }
                        
                        gpus.append(gpu_info)
                        
                except Exception as e:
                    logger.error(f"nvidia gpu monitoring error: {e}")
                    return {"error": f"nvidia monitoring failed: {str(e)}"}
            
            if not gpus:
                return {
                    "message": "no gpus detected or gpu monitoring not available",
                    "nvidia_support": NVIDIA_AVAILABLE,
                    "install_instructions": "install nvidia-ml-py: pip install nvidia-ml-py"
                }
                
            return {"gpus": gpus, "count": len(gpus)}
            
        return self.get_cached_or_fresh_metrics("gpu", fetch_gpu)
    
    def get_memory_metrics(self) -> Dict[str, Any]:
        """get ram usage information"""
        def fetch_memory():
            virtual_memory = psutil.virtual_memory()
            swap_memory = psutil.swap_memory()
            
            return {
                "virtual_memory": {
                    "total_mb": virtual_memory.total // (1024 * 1024),
                    "used_mb": virtual_memory.used // (1024 * 1024),
                    "free_mb": virtual_memory.free // (1024 * 1024),
                    "available_mb": virtual_memory.available // (1024 * 1024),
                    "usage_percent": round(virtual_memory.percent, 2),
                    "cached_mb": getattr(virtual_memory, 'cached', 0) // (1024 * 1024),
                    "buffers_mb": getattr(virtual_memory, 'buffers', 0) // (1024 * 1024)
                },
                "swap_memory": {
                    "total_mb": swap_memory.total // (1024 * 1024),
                    "used_mb": swap_memory.used // (1024 * 1024),
                    "free_mb": swap_memory.free // (1024 * 1024),
                    "usage_percent": round(swap_memory.percent, 2)
                }
            }
            
        return self.get_cached_or_fresh_metrics("memory", fetch_memory)
    
    def get_disk_metrics(self) -> Dict[str, Any]:
        """get disk space information"""
        def fetch_disk():
            disks = []
            seen_devices = set()  # track unique devices to avoid duplicates

            for partition in psutil.disk_partitions():
                try:
                    # skip special filesystems
                    if partition.fstype in ['tmpfs', 'devtmpfs', 'squashfs']:
                        continue

                    # skip bind mounts (files mounted as filesystems)
                    import os
                    if os.path.isfile(partition.mountpoint):
                        continue

                    # avoid duplicate entries for the same device
                    device_key = (partition.device, partition.fstype)
                    if device_key in seen_devices:
                        continue
                    seen_devices.add(device_key)

                    # only include standard mount points (not deep file paths)
                    if partition.mountpoint.count('/') > 3:  # skip deep nested mounts
                        continue

                    usage = psutil.disk_usage(partition.mountpoint)

                    disk_info = {
                        "device": partition.device,
                        "mountpoint": partition.mountpoint,
                        "filesystem": partition.fstype,
                        "total_gb": round(usage.total / (1024**3), 2),
                        "used_gb": round(usage.used / (1024**3), 2),
                        "free_gb": round(usage.free / (1024**3), 2),
                        "usage_percent": round((usage.used / usage.total) * 100, 2)
                    }

                    disks.append(disk_info)

                except (PermissionError, OSError):
                    # skip inaccessible drives
                    continue

            return {"disks": disks, "count": len(disks)}
            
        return self.get_cached_or_fresh_metrics("disk", fetch_disk)
    
    def get_all_metrics(self) -> Dict[str, Any]:
        """get all system metrics combined"""
        return {
            "cpu": self.get_cpu_metrics(),
            "gpu": self.get_gpu_metrics(),
            "memory": self.get_memory_metrics(),
            "disk": self.get_disk_metrics(),
            "system_info": {
                "platform": psutil.os.name,
                "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat(),
                "uptime_seconds": time.time() - psutil.boot_time()
            }
        }

# global instance
system_metrics_api = None

def init():
    """initialise the extension"""
    global system_metrics_api
    try:
        system_metrics_api = SystemMetricsAPI()
        logger.info("ComfyUI-otoySKW-SystemMetrics Extension loaded successfully")
        print("=== ComfyUI-otoySKW-SystemMetrics API ===")
        print("Available endpoints:")
        print("  GET /api/system/cpu     - CPU metrics")
        print("  GET /api/system/gpu     - GPU metrics")
        print("  GET /api/system/memory  - Memory metrics")
        print("  GET /api/system/disk    - Disk metrics")
        print("  GET /api/system/all     - All metrics")
        print("  GET /api/system/info    - API info")
        print("nvidia gpu support:", "yes" if NVIDIA_AVAILABLE else "no missing packages")
        
    except Exception as e:
        logger.error(f"Failed to initialise ComfyUI-otoySKW-SystemMetrics API: {e}")
        raise

# comfyui extension hooks
NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}

# initialise when module loads
init()
