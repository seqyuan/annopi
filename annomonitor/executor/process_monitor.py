import os
from typing import Optional


class ProcessMonitor:
    def is_alive(self, pid: Optional[int]) -> bool:
        if pid is None:
            return False
        try:
            os.kill(pid, 0)
            return True
        except (ProcessLookupError, PermissionError):
            return False
        except (TypeError, OSError):
            return False
