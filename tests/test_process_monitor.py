import os
import pytest
from annomonitor.executor.process_monitor import ProcessMonitor


def test_current_process_is_alive():
    monitor = ProcessMonitor()
    assert monitor.is_alive(os.getpid()) is True


def test_nonexistent_process():
    monitor = ProcessMonitor()
    assert monitor.is_alive(999999999) is False


def test_none_pid():
    monitor = ProcessMonitor()
    assert monitor.is_alive(None) is False
