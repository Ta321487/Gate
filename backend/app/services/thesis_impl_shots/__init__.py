"""系统实现页截图：图位与 chapter5 同源；预览已起时静默采图。"""

from .capture import capture_impl_shots, suggest_capture_creds
from .store import (
    impl_shots_dir,
    load_manifest,
    load_progress,
    merge_status,
    save_manifest,
)

__all__ = [
    "capture_impl_shots",
    "suggest_capture_creds",
    "impl_shots_dir",
    "load_manifest",
    "load_progress",
    "merge_status",
    "save_manifest",
]
