"""B1 — test canary sticky của riêng tôi."""

from lab.canary import StickyRouter

SESSIONS = [f"ticket-{i}" for i in range(500)]


def test_ramp_up_never_moves_open_sessions():
    """Tăng 5% -> 25% -> 50%: ticket đang mở không bao giờ đổi cohort.

    Test này FAIL nếu `assign` bốc thăm lại theo tỉ lệ hiện tại: ở 50%, khoảng 45% session đã gán "stable"
    lúc 5% sẽ có bucket < 50 và bị chuyển sang "canary" giữa chừng.
    """
    r = StickyRouter()
    r.set_percent(5)
    first = {s: r.assign(s) for s in SESSIONS}
    assert 0 < sum(c == "canary" for c in first.values()) < len(SESSIONS) * 0.15

    for pct in (25, 50):
        r.set_percent(pct)
        for s in SESSIONS:
            assert r.assign(s) == first[s], f"{s} đổi bundle khi tăng canary lên {pct}%"


def test_new_sessions_follow_current_percent():
    """Session MỚI dùng tỉ lệ hiện tại: ở 50% có khoảng một nửa đi canary."""
    r = StickyRouter()
    r.set_percent(50)
    canary = sum(r.assign(s) == "canary" for s in SESSIONS)
    assert len(SESSIONS) * 0.4 < canary < len(SESSIONS) * 0.6


def test_abort_drains_canary_and_routes_new_sessions_to_stable():
    r = StickyRouter()
    r.set_percent(50)
    before = {s: r.assign(s) for s in SESSIONS[:100]}
    expected_drain = sorted(s for s, c in before.items() if c == "canary")

    drained = r.abort()
    assert drained == expected_drain and drained, "abort phải trả đúng session canary đang mở, sắp xếp tăng dần"
    assert r.canary_percent == 0

    # Session mới sau abort luôn stable, kể cả khi ai đó lỡ set lại tỉ lệ.
    r.set_percent(100)
    assert all(r.assign(s) == "stable" for s in SESSIONS[100:])
    # Session cũ vẫn giữ cohort cũ cho tới khi đóng (drain có kiểm soát).
    assert all(r.assign(s) == before[s] for s in SESSIONS[:100])


def test_end_session_releases_assignment():
    r = StickyRouter()
    r.set_percent(100)
    assert r.assign("t-1") == "canary"
    r.end_session("t-1")
    r.set_percent(0)
    assert r.assign("t-1") == "stable"  # ticket mới cùng id được gán lại theo tỉ lệ hiện tại
