from edge.event_filter import EventFilter
from edge.event_publisher import RateLimiter, encode_defect_event

def test_filter_suppresses_normal_and_cooldown():
    f = EventFilter(cooldown_seconds=60)
    assert not f.should_publish("cam", "normal", .99, .01, now=1)
    assert f.should_publish("cam", "scratch", .9, .8, now=2)
    assert not f.should_publish("cam", "scratch", .9, .8, now=3)

def test_rate_limiter_and_payload_bound():
    limiter = RateLimiter(max_per_second=1)
    assert limiter.allow(now=1)
    assert not limiter.allow(now=1.1)
    try:
        encode_defect_event({"defect_class": "normal"})
        assert False, "normal events must be refused"
    except ValueError:
        pass
