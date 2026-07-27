def test_should_measure_all_mode(collector):
    collector.CONFIG["NETWORK_FILTER_MODE"] = "all"
    collector.CONFIG["NETWORK_FILTER_LIST"] = ["WiFi: Other"]
    assert collector.should_measure_on_network("WiFi: Home") is True


def test_should_measure_allowlist(collector):
    collector.CONFIG["NETWORK_FILTER_MODE"] = "allowlist"
    collector.CONFIG["NETWORK_FILTER_LIST"] = ["WiFi: Home"]
    assert collector.should_measure_on_network("WiFi: Home") is True
    assert collector.should_measure_on_network("WiFi: Cafe") is False
    assert collector.should_measure_on_network("Home") is True  # substring


def test_should_measure_allowlist_empty_blocks(collector):
    collector.CONFIG["NETWORK_FILTER_MODE"] = "allowlist"
    collector.CONFIG["NETWORK_FILTER_LIST"] = []
    assert collector.should_measure_on_network("WiFi: Home") is False


def test_should_measure_denylist(collector):
    collector.CONFIG["NETWORK_FILTER_MODE"] = "denylist"
    collector.CONFIG["NETWORK_FILTER_LIST"] = ["WiFi: Cafe"]
    assert collector.should_measure_on_network("WiFi: Home") is True
    assert collector.should_measure_on_network("WiFi: Cafe") is False


def test_network_rule_matches_case_insensitive(collector):
    assert collector.network_rule_matches("wifi: home", "WiFi: Home") is True
    assert collector.network_rule_matches("Home", "WiFi: HomeNet") is True
