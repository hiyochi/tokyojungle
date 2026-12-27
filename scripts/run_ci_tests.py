"""Run the self-contained Python test scripts used by GitHub Actions CI.

    python scripts/run_ci_tests.py [test_name.py ...]

Most tests in tests/ are standalone scripts (run as `python tests/test_*.py`, not
pytest test functions). Many of them need files that must never be committed:
`input/EBOOT.ELF` / game data, the recompiled `generated/` tree, a built
`build-clang/tokyojungle.exe`, or hard-coded backup paths on the original author's
machine. The list below is the subset that runs from a clean checkout plus the
pinned, patched `../ps3recomp` checkout (see .github/workflows/tests.yml).

Set `RUN_ALL_TESTS=1` (or pass test file names) to run a custom selection instead.
"""
from pathlib import Path
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]

CI_TESTS = [
    "test_argb_upload.py",
    "test_blit_snapshot_pool.py",
    "test_callback_mutex_ownership.py",
    "test_callback_stack_pool.py",
    "test_commerce_context_abi.py",
    "test_constant_diagnostic_cost.py",
    "test_depth_texture_owner.py",
    "test_display_coverage.py",
    "test_fifo_group_perf.py",
    "test_fifo_mapping_cache.py",
    "test_flip_timeline_close_dump.py",
    "test_font_guest_transfer.py",
    "test_font_renderer_lifecycle.py",
    "test_fps_trace_mode.py",
    "test_frame_profiler_thread.py",
    "test_fs_fsync_readonly.py",
    "test_generated_vm_write_watch.py",
    "test_geometry_producer_trace.py",
    "test_gpu_completion_attribution.py",
    "test_gpu_queue_priority.py",
    "test_gpu_scratch_reuse.py",
    "test_guest_stack_reservations.py",
    "test_heap_request_overflow.py",
    "test_hot_launch_options.py",
    "test_l10n_guest_converter.py",
    "test_loader_result_trace.py",
    "test_main_texture_mirror_order.py",
    "test_movie_descriptor_lifecycle.py",
    "test_movie_frame_hold.py",
    "test_movie_loader_completion.py",
    "test_null_srv_reuse.py",
    "test_pad_input_observation.py",
    "test_pamf_demux.py",
    "test_ppu_callback_safe_point.py",
    "test_prefix_cost.py",
    "test_prefix_gpu_cost.py",
    "test_prefix_prepare_decision.py",
    "test_prefix_wait_trace.py",
    "test_region_table.py",
    "test_reservation_tracking.py",
    "test_rsx_clear_region.py",
    "test_rsx_context_reset.py",
    "test_rsx_reference_repeat_loop.py",
    "test_snapshot_bytes_equal.py",
    "test_spu_estimate_interpolation.py",
    "test_spu_extended_multiply.py",
    "test_sys_fs_fsync_readonly.py",
    "test_texture_layout_copy.py",
    "test_texture_write_watch.py",
    "test_title_save_probe.py",
    "test_transfer_phase_mode.py",
    "test_vertex_dump_option_cache.py",
    "test_vp_ucode_hash_reuse.py",
    "test_watchdog_rip_resolution.py",
    "test_write_watch_reservation_modes.py",
]


def main():
    if len(sys.argv) > 1:
        names = [Path(a).name for a in sys.argv[1:]]
    elif os.environ.get("RUN_ALL_TESTS"):
        names = sorted(p.name for p in (ROOT / "tests").glob("test_*.py"))
    else:
        names = CI_TESTS

    ps3recomp = ROOT.parent / "ps3recomp"
    if not ps3recomp.is_dir():
        print(f"error: expected patched ps3recomp checkout at {ps3recomp}", file=sys.stderr)
        return 2

    failures = []
    started = time.monotonic()
    for i, name in enumerate(names, 1):
        path = ROOT / "tests" / name
        if not path.is_file():
            failures.append(name)
            print(f"[{i}/{len(names)}] MISSING {name}", flush=True)
            continue
        t0 = time.monotonic()
        try:
            proc = subprocess.run(
                [sys.executable, str(path)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=180,
            )
            ok = proc.returncode == 0
            out = proc.stdout + proc.stderr
        except subprocess.TimeoutExpired:
            ok = False
            out = "timed out after 180s"
        dt = time.monotonic() - t0
        print(f"[{i}/{len(names)}] {'PASS' if ok else 'FAIL'} {name} ({dt:.1f}s)", flush=True)
        if not ok:
            failures.append(name)
            print("----- output -----\n" + out[-8000:] + "\n------------------", flush=True)

    print(f"\n{len(names) - len(failures)}/{len(names)} passed in {time.monotonic() - started:.0f}s")
    if failures:
        print("Failed: " + ", ".join(failures), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
