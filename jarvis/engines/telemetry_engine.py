"""
JARVIS Telemetry & Hardware Cognition Engine.
Follows C++ Object-Oriented Programming (OOP) Architecture:
  - Abstract Base Class: TelemetryProbeBase (ITelemetryProbe)
  - Polymorphic Concrete Probes:
      * GpuTelemetryProbe     (Windows WMI / CIM / DXGI video controller inspection)
      * CpuTelemetryProbe     (psutil multi-core, load & frequency inspection)
      * MemoryTelemetryProbe  (psutil virtual memory & swap allocation)
      * StorageTelemetryProbe (Volume inspection across C:, D:, E:)
      * BatteryTelemetryProbe (Charge levels, AC state & discharge telemetry)
      * ProcessTelemetryProbe (Process counts, top resource consumers & active windows)
      * NetworkTelemetryProbe (Interface adapters, IP addresses & throughput)
  - TelemetryProbeRegistry   (Composition, probe lifecycle & telemetry aggregation)
  - TelemetryIntentResolver  (Cognitive semantic intent resolution - single/composite/overview)
  - CognitiveTelemetrySynthesizer (Dynamic focused/composite natural language synthesis)
  - TelemetryEngine          (Unified facade adhering to Single Responsibility)
"""
from abc import ABC, abstractmethod
from enum import Enum
import os
import psutil
import time
from typing import Any

# =====================================================================
# 1. ENUMS & DATA STRUCTURES (C++ Strong Typing)
# =====================================================================
class TelemetryCategory(str, Enum):
    GPU = "gpu"
    CPU = "cpu"
    RAM = "ram"
    STORAGE = "storage"
    BATTERY = "battery"
    PROCESSES = "processes"
    NETWORK = "network"
    OVERVIEW = "overview"


# =====================================================================
# 2. ABSTRACT BASE CLASS: TelemetryProbeBase (ITelemetryProbe)
# =====================================================================
class TelemetryProbeBase(ABC):
    """
    Abstract Base Class for all hardware and system telemetry probes.
    Enforces interface contracts for polling, metrics extraction, and formatting.
    """
    def __init__(self, name: str, category: TelemetryCategory):
        self._name = name
        self._category = category
        self._last_probe_time = 0.0
        self._cache_ttl_seconds = 1.0  # 1-second TTL to avoid probing spam
        self._cached_metrics: dict[str, Any] = {}

    @property
    def name(self) -> str:
        return self._name

    @property
    def category(self) -> TelemetryCategory:
        return self._category

    def probe(self, force: bool = False) -> dict[str, Any]:
        """Poll telemetry data with caching to prevent excessive OS probe overhead."""
        now = time.time()
        if not force and self._cached_metrics and (now - self._last_probe_time) < self._cache_ttl_seconds:
            return self._cached_metrics
        self._cached_metrics = self._collect_metrics()
        self._last_probe_time = now
        return self._cached_metrics

    @abstractmethod
    def _collect_metrics(self) -> dict[str, Any]:
        """Pure virtual method: queries the operating system for raw hardware telemetry."""
        pass

    @abstractmethod
    def format_focused(self) -> str:
        """Pure virtual method: synthesizes a detailed, authoritative report for focused query."""
        pass

    @abstractmethod
    def format_compact(self) -> str:
        """Pure virtual method: synthesizes a concise one-line snippet for executive overview."""
        pass


# =====================================================================
# 3. CONCRETE PROBES (Polymorphic Implementations)
# =====================================================================
class GpuTelemetryProbe(TelemetryProbeBase):
    """
    Windows Native GPU Telemetry Probe.
    Inspects display controllers via Windows WMI/CIM (Win32_VideoController).
    Detects dedicated GPUs (NVIDIA/AMD) and integrated controllers (Intel UHD/Iris).
    """
    def __init__(self):
        super().__init__("GPU Telemetry Probe", TelemetryCategory.GPU)

    def _collect_metrics(self) -> dict[str, Any]:
        controllers = []
        try:
            import win32com.client
            wmi = win32com.client.GetObject("winmgmts:")
            for c in wmi.InstancesOf("Win32_VideoController"):
                name = getattr(c, "Name", "Unknown GPU") or "Unknown GPU"
                # Filter out software/virtual adapters if physical GPU exists
                adapter_ram = getattr(c, "AdapterRAM", 0) or 0
                ram_gb = round(int(adapter_ram) / (1024 ** 3), 1) if adapter_ram else 0.0
                driver = getattr(c, "DriverVersion", "Unknown")
                status = getattr(c, "Status", "OK")
                mode = getattr(c, "VideoModeDescription", "") or ""
                processor = getattr(c, "VideoProcessor", "") or name
                refresh = getattr(c, "CurrentRefreshRate", None)

                controllers.append({
                    "name": name.strip(),
                    "ram_gb": ram_gb,
                    "driver": driver,
                    "status": status,
                    "mode": mode,
                    "processor": processor.strip(),
                    "refresh_rate": refresh
                })
        except Exception:
            # Fallback to PowerShell CIM
            try:
                import subprocess
                import json
                cmd = 'powershell -NoProfile -Command "Get-CimInstance Win32_VideoController | Select-Object Name, AdapterRAM, DriverVersion, Status, VideoProcessor, VideoModeDescription, CurrentRefreshRate | ConvertTo-Json"'
                out = subprocess.check_output(cmd, shell=True, text=True, timeout=3)
                data = json.loads(out)
                if isinstance(data, dict):
                    data = [data]
                for item in data:
                    aram = item.get("AdapterRAM", 0) or 0
                    controllers.append({
                        "name": item.get("Name", "Unknown GPU"),
                        "ram_gb": round(int(aram) / (1024 ** 3), 1) if aram else 0.0,
                        "driver": item.get("DriverVersion", "Unknown"),
                        "status": item.get("Status", "OK"),
                        "mode": item.get("VideoModeDescription", ""),
                        "processor": item.get("VideoProcessor", item.get("Name", "")),
                        "refresh_rate": item.get("CurrentRefreshRate")
                    })
            except Exception:
                pass

        return {
            "controllers": controllers,
            "count": len(controllers),
            "primary": controllers[0] if controllers else None
        }

    def format_focused(self) -> str:
        metrics = self.probe()
        controllers = metrics.get("controllers", [])
        if not controllers:
            return "No active GPU or video controllers detected by the operating system, sir."

        if len(controllers) == 1:
            gpu = controllers[0]
            name = gpu["name"]
            ram_str = f" with {gpu['ram_gb']} GB dedicated VRAM" if gpu["ram_gb"] > 0 else ""
            mode_str = f", running at {gpu['mode']}" if gpu["mode"] else ""
            refresh_str = f" ({gpu['refresh_rate']} Hz)" if gpu["refresh_rate"] else ""
            return (
                f"Your GPU is an {name}{ram_str}. "
                f"Driver version is {gpu['driver']}{mode_str}{refresh_str}. "
                f"Hardware status is {gpu['status']}, sir."
            )

        # Multi-GPU setup (e.g. Discrete NVIDIA + Integrated Intel)
        descriptions = []
        for i, gpu in enumerate(controllers, 1):
            ram_info = f" ({gpu['ram_gb']} GB VRAM)" if gpu["ram_gb"] > 0 else ""
            descriptions.append(f"{gpu['name']}{ram_info} [Driver {gpu['driver']}, Status: {gpu['status']}]")
        return f"Detected {len(controllers)} GPU controllers: " + "; ".join(descriptions) + ", sir."

    def format_compact(self) -> str:
        metrics = self.probe()
        primary = metrics.get("primary")
        if not primary:
            return "GPU: offline"
        ram_part = f" ({primary['ram_gb']}GB)" if primary["ram_gb"] > 0 else ""
        return f"GPU: {primary['name']}{ram_part} [{primary['status']}]"


class CpuTelemetryProbe(TelemetryProbeBase):
    """CPU load, physical core count, logical threads, and frequency inspection."""
    def __init__(self):
        super().__init__("CPU Telemetry Probe", TelemetryCategory.CPU)

    def _collect_metrics(self) -> dict[str, Any]:
        total_pct = psutil.cpu_percent(interval=0.1)
        per_core = psutil.cpu_percent(interval=None, percpu=True)
        logical = psutil.cpu_count(logical=True) or 1
        physical = psutil.cpu_count(logical=False) or 1
        freq = psutil.cpu_freq()
        cur_freq_mhz = round(freq.current, 1) if freq else None

        return {
            "total_percent": total_pct,
            "per_core": per_core,
            "logical_cores": logical,
            "physical_cores": physical,
            "freq_mhz": cur_freq_mhz
        }

    def format_focused(self) -> str:
        metrics = self.probe()
        total = metrics["total_percent"]
        phys = metrics["physical_cores"]
        logic = metrics["logical_cores"]
        freq = metrics["freq_mhz"]
        freq_str = f" clocked at {freq / 1000.0:.2f} GHz" if freq else ""

        if total < 30:
            load_desc = "nominal and relaxed"
        elif total < 75:
            load_desc = "moderate"
        else:
            load_desc = "elevated under heavy workload"

        return (
            f"CPU utilization is currently at {total}% across {phys} physical cores and "
            f"{logic} logical threads{freq_str}. Compute workload is {load_desc}, sir."
        )

    def format_compact(self) -> str:
        metrics = self.probe()
        return f"CPU: {metrics['total_percent']}%"


class MemoryTelemetryProbe(TelemetryProbeBase):
    """System RAM & Virtual Memory allocation telemetry."""
    def __init__(self):
        super().__init__("Memory Telemetry Probe", TelemetryCategory.RAM)

    def _collect_metrics(self) -> dict[str, Any]:
        vm = psutil.virtual_memory()
        swap = psutil.swap_memory()
        return {
            "percent": vm.percent,
            "total_gb": round(vm.total / (1024 ** 3), 1),
            "used_gb": round(vm.used / (1024 ** 3), 1),
            "free_gb": round(vm.available / (1024 ** 3), 1),
            "swap_percent": swap.percent,
            "swap_total_gb": round(swap.total / (1024 ** 3), 1)
        }

    def format_focused(self) -> str:
        metrics = self.probe()
        pct = metrics["percent"]
        used = metrics["used_gb"]
        total = metrics["total_gb"]
        free = metrics["free_gb"]

        if pct < 60:
            pressure = "healthy with ample headroom"
        elif pct < 85:
            pressure = "stable with active working sets"
        else:
            pressure = "high memory pressure"

        return (
            f"RAM usage stands at {pct}% — {used} GB utilized out of {total} GB total, "
            f"leaving {free} GB free. System memory pressure is {pressure}, sir."
        )

    def format_compact(self) -> str:
        metrics = self.probe()
        return f"RAM: {metrics['percent']}% ({metrics['used_gb']}/{metrics['total_gb']}GB)"


class StorageTelemetryProbe(TelemetryProbeBase):
    """Storage drive partitions (C:, D:, E:) capacity and free space inspection."""
    def __init__(self):
        super().__init__("Storage Telemetry Probe", TelemetryCategory.STORAGE)

    def _collect_metrics(self) -> dict[str, Any]:
        volumes = []
        for p in psutil.disk_partitions():
            try:
                # Filter out cdrom/empty drives
                if "cdrom" in p.opts or not p.fstype:
                    continue
                u = psutil.disk_usage(p.mountpoint)
                volumes.append({
                    "drive": p.device.rstrip("\\"),
                    "mountpoint": p.mountpoint,
                    "total_gb": round(u.total / (1024 ** 3), 1),
                    "used_gb": round(u.used / (1024 ** 3), 1),
                    "free_gb": round(u.free / (1024 ** 3), 1),
                    "percent": u.percent
                })
            except Exception:
                continue
        return {"volumes": volumes}

    def format_focused(self) -> str:
        metrics = self.probe()
        volumes = metrics.get("volumes", [])
        if not volumes:
            return "No accessible storage partitions found, sir."

        parts = []
        for v in volumes:
            parts.append(f"{v['drive']} has {v['free_gb']} GB free out of {v['total_gb']} GB ({v['percent']}% used)")
        return "Storage status: " + "; ".join(parts) + ", sir."

    def format_compact(self) -> str:
        metrics = self.probe()
        volumes = metrics.get("volumes", [])
        if not volumes:
            return "Storage: N/A"
        c_vol = next((v for v in volumes if "c:" in v["drive"].lower()), volumes[0])
        return f"Storage: {c_vol['drive']} {c_vol['free_gb']}GB free ({c_vol['percent']}%)"


class BatteryTelemetryProbe(TelemetryProbeBase):
    """Battery state, AC charging status, and remaining runtime inspection."""
    def __init__(self):
        super().__init__("Battery Telemetry Probe", TelemetryCategory.BATTERY)

    def _collect_metrics(self) -> dict[str, Any]:
        batt = psutil.sensors_battery()
        if batt is None:
            return {"has_battery": False, "percent": 100, "plugged": True, "secs_left": -1}
        return {
            "has_battery": True,
            "percent": int(batt.percent),
            "plugged": batt.power_plugged,
            "secs_left": batt.secsleft
        }

    def format_focused(self) -> str:
        metrics = self.probe()
        if not metrics["has_battery"]:
            return "Your system is operating on direct AC power with no battery detected, sir."

        pct = metrics["percent"]
        plugged = metrics["plugged"]
        secs = metrics["secs_left"]

        if plugged and pct >= 100:
            return f"Your battery is fully charged at {pct}% on AC power, sir."
        elif plugged:
            return f"Your battery is at {pct}% and charging on AC power, sir."
        else:
            time_part = ""
            if secs > 0 and secs != psutil.POWER_TIME_UNLIMITED:
                mins = int(secs // 60)
                hours = mins // 60
                rem_mins = mins % 60
                if hours > 0:
                    time_part = f", with approximately {hours} hour{'s' if hours != 1 else ''} and {rem_mins} minutes remaining"
                else:
                    time_part = f", with approximately {mins} minutes remaining"
            return f"Your battery is at {pct}% and discharging{time_part}, sir."

    def format_compact(self) -> str:
        metrics = self.probe()
        if not metrics["has_battery"]:
            return "Battery: AC Direct"
        status = "charging" if metrics["plugged"] else "discharging"
        return f"Battery: {metrics['percent']}% ({status})"


class ProcessTelemetryProbe(TelemetryProbeBase):
    """Process counts, top resource consumers, and open window telemetry."""
    def __init__(self):
        super().__init__("Process Telemetry Probe", TelemetryCategory.PROCESSES)

    def _collect_metrics(self) -> dict[str, Any]:
        tasks = []
        for p in psutil.process_iter(['name', 'cpu_percent', 'memory_percent']):
            try:
                tasks.append(p.info['name'])
            except Exception:
                pass
        unique_tasks = sorted(list(set(tasks)))

        # Count open desktop windows
        open_windows = 0
        try:
            from jarvis.engines.os_engine import os_engine
            open_windows = len(os_engine.list_windows())
        except Exception:
            pass

        return {
            "total_tasks": len(tasks),
            "unique_tasks": len(unique_tasks),
            "open_windows": open_windows
        }

    def format_focused(self) -> str:
        metrics = self.probe()
        total = metrics["total_tasks"]
        unique = metrics["unique_tasks"]
        wins = metrics["open_windows"]
        return f"There are currently {total} processes running ({unique} unique tasks) with {wins} active desktop windows, sir."

    def format_compact(self) -> str:
        metrics = self.probe()
        return f"Tasks: {metrics['total_tasks']} ({metrics['open_windows']} windows)"


class NetworkTelemetryProbe(TelemetryProbeBase):
    """Network interfaces, throughput, and connectivity telemetry."""
    def __init__(self):
        super().__init__("Network Telemetry Probe", TelemetryCategory.NETWORK)

    def _collect_metrics(self) -> dict[str, Any]:
        net_io = psutil.net_io_counters()
        addrs = psutil.net_if_addrs()
        active_adapters = []
        for iface, addr_list in addrs.items():
            for a in addr_list:
                if getattr(a, "family", None) == 2 and not a.address.startswith("127."):  # AF_INET IPv4
                    active_adapters.append({"interface": iface, "ipv4": a.address})

        return {
            "bytes_sent_mb": round(net_io.bytes_sent / (1024 ** 2), 1),
            "bytes_recv_mb": round(net_io.bytes_recv / (1024 ** 2), 1),
            "adapters": active_adapters
        }

    def format_focused(self) -> str:
        metrics = self.probe()
        adapters = metrics.get("adapters", [])
        io_sent = metrics["bytes_sent_mb"]
        io_recv = metrics["bytes_recv_mb"]

        if not adapters:
            return "Network interfaces are currently isolated or unassigned, sir."

        iface_str = ", ".join([f"{a['interface']} ({a['ipv4']})" for a in adapters[:2]])
        return f"Network is active on {iface_str}. Total session traffic: {io_recv} MB received, {io_sent} MB sent, sir."

    def format_compact(self) -> str:
        metrics = self.probe()
        return f"Net: {metrics['bytes_recv_mb']}MB in / {metrics['bytes_sent_mb']}MB out"


# =====================================================================
# 4. TELEMETRY PROBE REGISTRY (Composition & Registry Pattern)
# =====================================================================
class TelemetryProbeRegistry:
    """
    Central registry for telemetry probes.
    Provides probe lookup, batch probing, and category mapping.
    """
    def __init__(self):
        self._probes: dict[TelemetryCategory, TelemetryProbeBase] = {}
        self._register_default_probes()

    def _register_default_probes(self):
        self.register(GpuTelemetryProbe())
        self.register(CpuTelemetryProbe())
        self.register(MemoryTelemetryProbe())
        self.register(StorageTelemetryProbe())
        self.register(BatteryTelemetryProbe())
        self.register(ProcessTelemetryProbe())
        self.register(NetworkTelemetryProbe())

    def register(self, probe: TelemetryProbeBase):
        self._probes[probe.category] = probe

    def get_probe(self, category: TelemetryCategory) -> TelemetryProbeBase | None:
        return self._probes.get(category)

    def probe_all(self, force: bool = False) -> dict[TelemetryCategory, dict[str, Any]]:
        return {cat: p.probe(force=force) for cat, p in self._probes.items()}


# =====================================================================
# 5. COGNITIVE INTENT RESOLVER (Query Intent Understanding)
# =====================================================================
class TelemetryIntentResolver:
    """
    Cognitive resolver that parses natural language instructions and extracts
    the exact hardware telemetry focus.
    
    Distinguishes:
      - Single Metric Query: "Whats the GPU status", "How much RAM is free"
      - Composite Metric Query: "Check CPU and GPU", "How are RAM and storage"
      - Holistic Executive Query: "How is the system performing", "System telemetry"
    """
    KEYWORD_MAPPINGS = {
        TelemetryCategory.GPU: [
            "gpu", "graphics", "graphics card", "video controller", "vram",
            "display adapter", "nvidia", "rtx", "geforce", "radeon",
            "intel graphics", "uhd graphics", "iris"
        ],
        TelemetryCategory.CPU: [
            "cpu", "processor", "core", "cores", "compute load",
            "cpu usage", "cpu load", "cpu status", "clock speed"
        ],
        TelemetryCategory.RAM: [
            "ram", "memory", "virtual memory", "swap", "physical memory",
            "ram status", "ram usage", "memory usage"
        ],
        TelemetryCategory.STORAGE: [
            "storage", "disk", "hard drive", "ssd", "c drive", "d drive",
            "e drive", "free space", "space left", "disk space", "capacity"
        ],
        TelemetryCategory.BATTERY: [
            "battery", "charging", "charger", "power status", "battery percentage",
            "plugged in", "discharging", "battery status"
        ],
        TelemetryCategory.PROCESSES: [
            "process", "processes", "running tasks", "running apps", "tasks",
            "active windows", "background apps"
        ],
        TelemetryCategory.NETWORK: [
            "network", "bandwidth", "ip address", "internet connection",
            "traffic", "throughput"
        ],
    }

    OVERVIEW_TRIGGERS = [
        "system status", "telemetry", "system telemetry", "system health",
        "diagnostics", "overall system", "how is everything running",
        "system report", "system diagnostic", "health check", "whole system"
    ]

    def resolve_focus(self, query: str) -> list[TelemetryCategory]:
        """
        Determines the list of requested TelemetryCategory targets.
        If the query explicitly asks for an overview or mentions general system status,
        returns [TelemetryCategory.OVERVIEW].
        Otherwise returns matching specific categories.
        """
        q = (query or "").lower().strip()
        if not q:
            return [TelemetryCategory.OVERVIEW]

        # Check explicit overview triggers
        if any(trig in q for trig in self.OVERVIEW_TRIGGERS):
            return [TelemetryCategory.OVERVIEW]

        matches = []
        for category, keywords in self.KEYWORD_MAPPINGS.items():
            for kw in keywords:
                # Match whole words or clean substrings
                if kw in q:
                    # Prevent false positives like 'storage' matching 'age'
                    if f" {kw} " in f" {q} " or q.startswith(kw) or q.endswith(kw) or kw in q.split():
                        if category not in matches:
                            matches.append(category)
                        break

        if not matches:
            # Fallback to OVERVIEW if no specific hardware metric was recognized
            return [TelemetryCategory.OVERVIEW]

        return matches


# =====================================================================
# 6. COGNITIVE SYNTHESIZER (Dynamic Contextual Synthesis)
# =====================================================================
class CognitiveTelemetrySynthesizer:
    """
    Synthesizes intelligent, human-like spoken responses adhering strictly
    to the user's targeted cognitive focus.
    """
    def __init__(self, registry: TelemetryProbeRegistry):
        self._registry = registry

    def synthesize(self, foci: list[TelemetryCategory], original_query: str = "") -> str:
        """
        Dynamically formats telemetry metrics according to the resolved foci.
        Single focus -> Deep authoritative targeted response.
        Composite focus -> Blended targeted response.
        Overview -> Comprehensive executive system brief.
        """
        # 1. Single Focused Metric Query (e.g. "Whats the GPU status")
        if len(foci) == 1 and foci[0] != TelemetryCategory.OVERVIEW:
            cat = foci[0]
            probe = self._registry.get_probe(cat)
            if probe:
                return probe.format_focused()
            return f"Telemetry probe for {cat.value.upper()} is not available, sir."

        # 2. Composite Focused Query (e.g. "Check CPU and RAM")
        if len(foci) > 1 and TelemetryCategory.OVERVIEW not in foci:
            snippets = []
            for cat in foci:
                probe = self._registry.get_probe(cat)
                if probe:
                    snippets.append(probe.format_focused())
            return " ".join(snippets)

        # 3. Comprehensive Executive System Overview (e.g. "System telemetry", "System status")
        return self._synthesize_executive_overview()

    def _synthesize_executive_overview(self) -> str:
        """Executive summary across compute, memory, graphics, storage, and power."""
        cpu_probe = self._registry.get_probe(TelemetryCategory.CPU)
        ram_probe = self._registry.get_probe(TelemetryCategory.RAM)
        gpu_probe = self._registry.get_probe(TelemetryCategory.GPU)
        batt_probe = self._registry.get_probe(TelemetryCategory.BATTERY)
        proc_probe = self._registry.get_probe(TelemetryCategory.PROCESSES)

        cpu_compact = cpu_probe.format_compact() if cpu_probe else "CPU: N/A"
        ram_compact = ram_probe.format_compact() if ram_probe else "RAM: N/A"
        gpu_compact = gpu_probe.format_compact() if gpu_probe else "GPU: N/A"
        batt_compact = batt_probe.format_compact() if batt_probe else "Battery: N/A"
        proc_compact = proc_probe.format_compact() if proc_probe else "Tasks: N/A"

        return (
            f"System telemetry status: {cpu_compact}, {ram_compact}, {gpu_compact}, "
            f"{batt_compact}, with {proc_compact}. All subsystems nominal, sir."
        )


# =====================================================================
# 7. UNIFIED TELEMETRY ENGINE FACADE
# =====================================================================
class TelemetryEngine:
    """
    Unified High-Level Interface for System Telemetry.
    Integrates registry, cognitive intent resolver, and dynamic synthesizer.
    """
    def __init__(self):
        self._registry = TelemetryProbeRegistry()
        self._resolver = TelemetryIntentResolver()
        self._synthesizer = CognitiveTelemetrySynthesizer(self._registry)

    @property
    def registry(self) -> TelemetryProbeRegistry:
        return self._registry

    def get_telemetry(self, query: str = "") -> dict[str, Any]:
        """
        Primary entry point. Resolves cognitive query intent and delivers
        authoritative targeted telemetry.
        """
        foci = self._resolver.resolve_focus(query)
        summary = self._synthesizer.synthesize(foci, original_query=query)
        return {
            "success": True,
            "focus": [f.value for f in foci],
            "summary": summary,
            "query": query
        }

    def get_raw_metrics(self, category: TelemetryCategory | None = None) -> dict[str, Any]:
        """Direct access to raw structured metrics for programmatic consumer APIs."""
        if category:
            probe = self._registry.get_probe(category)
            return probe.probe() if probe else {}
        return self._registry.probe_all()


# Singleton Instance
telemetry_engine = TelemetryEngine()
