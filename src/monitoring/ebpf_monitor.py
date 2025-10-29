"""eBPF-based system monitoring for deep kernel insights"""

import asyncio
import os
import sys
import ctypes
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from collections import deque

try:
    from bcc import BPF
    BCC_AVAILABLE = True
except ImportError:
    BCC_AVAILABLE = False
    
from src.api.models import EBPFEvent
from src.config import settings

logger = logging.getLogger(__name__)

class EBPFMonitor:
    def __init__(self):
        self.bpf = None
        self.events = deque(maxlen=10000)
        self.is_running = False
        self.event_handlers = {}
        
        if not BCC_AVAILABLE:
            logger.warning("BCC not available, eBPF monitoring disabled")
            return
            
        # Check if running as root (required for eBPF)
        if os.geteuid() != 0:
            logger.warning("eBPF monitoring requires root privileges")
            return
            
        self._setup_ebpf_programs()
        
    def _setup_ebpf_programs(self):
        """Setup eBPF programs for various monitoring tasks"""
        if not BCC_AVAILABLE:
            return
            
        # eBPF program for system call monitoring
        syscall_program = """
        #include <uapi/linux/ptrace.h>
        #include <linux/sched.h>
        
        struct syscall_data_t {
            u32 pid;
            u32 tid;
            u64 ts;
            u64 syscall_id;
            char comm[TASK_COMM_LEN];
        };
        
        BPF_PERF_OUTPUT(syscall_events);
        BPF_HASH(start_time, u32);
        
        int trace_sys_enter(struct pt_regs *ctx, long id) {
            u32 pid = bpf_get_current_pid_tgid() >> 32;
            u64 ts = bpf_ktime_get_ns();
            
            struct syscall_data_t data = {};
            data.pid = pid;
            data.tid = bpf_get_current_pid_tgid();
            data.ts = ts;
            data.syscall_id = id;
            bpf_get_current_comm(&data.comm, sizeof(data.comm));
            
            syscall_events.perf_submit(ctx, &data, sizeof(data));
            start_time.update(&pid, &ts);
            
            return 0;
        }
        """
        
        # eBPF program for process monitoring
        process_program = """
        #include <uapi/linux/ptrace.h>
        #include <linux/sched.h>
        
        struct process_data_t {
            u32 pid;
            u32 ppid;
            u64 ts;
            char comm[TASK_COMM_LEN];
            char filename[256];
        };
        
        BPF_PERF_OUTPUT(process_events);
        
        int trace_process_exec(struct pt_regs *ctx) {
            struct process_data_t data = {};
            data.pid = bpf_get_current_pid_tgid() >> 32;
            data.ppid = bpf_get_current_pid_tgid();
            data.ts = bpf_ktime_get_ns();
            bpf_get_current_comm(&data.comm, sizeof(data.comm));
            
            process_events.perf_submit(ctx, &data, sizeof(data));
            return 0;
        }
        """
        
        # eBPF program for network monitoring
        network_program = """
        #include <uapi/linux/ptrace.h>
        #include <net/sock.h>
        #include <bcc/proto.h>
        
        struct network_data_t {
            u32 pid;
            u64 ts;
            u32 saddr;
            u32 daddr;
            u16 sport;
            u16 dport;
            u64 bytes;
            char comm[TASK_COMM_LEN];
        };
        
        BPF_PERF_OUTPUT(network_events);
        
        int trace_tcp_send(struct pt_regs *ctx, struct sock *sk, struct msghdr *msg, size_t size) {
            struct network_data_t data = {};
            data.pid = bpf_get_current_pid_tgid() >> 32;
            data.ts = bpf_ktime_get_ns();
            data.bytes = size;
            bpf_get_current_comm(&data.comm, sizeof(data.comm));
            
            // Extract network info
            u16 family = sk->__sk_common.skc_family;
            if (family == AF_INET) {
                data.saddr = sk->__sk_common.skc_rcv_saddr;
                data.daddr = sk->__sk_common.skc_daddr;
                data.sport = sk->__sk_common.skc_num;
                data.dport = sk->__sk_common.skc_dport;
            }
            
            network_events.perf_submit(ctx, &data, sizeof(data));
            return 0;
        }
        """
        
        try:
            # Initialize BPF with syscall monitoring
            self.bpf = BPF(text=syscall_program)
            self.bpf.attach_raw_tracepoint(tp="sys_enter", fn_name="trace_sys_enter")
            
            # Setup event handlers
            self.bpf["syscall_events"].open_perf_buffer(self._handle_syscall_event)
            
            logger.info("eBPF programs loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to setup eBPF programs: {e}")
            self.bpf = None
            
    async def start(self):
        """Start eBPF monitoring"""
        if not self.bpf:
            logger.warning("eBPF not available, skipping monitoring")
            return
            
        self.is_running = True
        logger.info("Starting eBPF monitoring...")
        
        # Start event polling loop
        asyncio.create_task(self._poll_events())
        
    async def stop(self):
        """Stop eBPF monitoring"""
        self.is_running = False
        if self.bpf:
            self.bpf.cleanup()
        logger.info("eBPF monitoring stopped")
        
    async def _poll_events(self):
        """Poll for eBPF events"""
        while self.is_running:
            try:
                if self.bpf:
                    self.bpf.perf_buffer_poll(timeout=100)
                await asyncio.sleep(0.1)
            except Exception as e:
                logger.error(f"Error polling eBPF events: {e}")
                await asyncio.sleep(1)
                
    def _handle_syscall_event(self, cpu, data, size):
        """Handle syscall events from eBPF"""
        try:
            # Parse the event data
            import ctypes
            
            class SyscallData(ctypes.Structure):
                _fields_ = [
                    ("pid", ctypes.c_uint32),
                    ("tid", ctypes.c_uint32),
                    ("ts", ctypes.c_uint64),
                    ("syscall_id", ctypes.c_uint64),
                    ("comm", ctypes.c_char * 16)
                ]
                
            event_data = ctypes.cast(data, ctypes.POINTER(SyscallData)).contents
            
            event = EBPFEvent(
                timestamp=datetime.now(),
                event_type="syscall",
                pid=event_data.pid,
                comm=event_data.comm.decode('utf-8', errors='replace'),
                details={
                    "syscall_id": event_data.syscall_id,
                    "tid": event_data.tid,
                    "kernel_time": event_data.ts
                }
            )
            
            self.events.append(event)
            
        except Exception as e:
            logger.error(f"Error handling syscall event: {e}")
            
    async def get_recent_events(self, limit: int = 100) -> List[EBPFEvent]:
        """Get recent eBPF events"""
        return list(self.events)[-limit:]
        
    async def get_events_by_type(self, event_type: str, limit: int = 100) -> List[EBPFEvent]:
        """Get events filtered by type"""
        filtered_events = [
            event for event in self.events 
            if event.event_type == event_type
        ]
        return filtered_events[-limit:]
        
    async def get_process_events(self, pid: Optional[int] = None, limit: int = 100) -> List[EBPFEvent]:
        """Get process-related events"""
        if pid:
            filtered_events = [
                event for event in self.events 
                if event.pid == pid
            ]
        else:
            filtered_events = list(self.events)
            
        return filtered_events[-limit:]