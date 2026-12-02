"""A firewall rule is only good if it covers this port, inbound, on TCP.

Codex's review (2026-11-15) found the old check accepted any rule *named* "Hail Hermes", so a stale rule
for another port read as healthy and autofix never added the one that was needed.
"""
from __future__ import annotations

from hail_hermes.doctor import _rule_covers_port

GOOD = """
Rule Name:                            Hail Hermes
----------------------------------------------------------------------
Enabled:                              Yes
Direction:                            In
Profiles:                             Private,Domain
LocalIP:                              Any
RemoteIP:                             Any
Protocol:                             TCP
LocalPort:                            8767
RemotePort:                           Any
Edge traversal:                       No
Action:                               Allow
"""

OTHER_PORT = GOOD.replace("LocalPort:                            8767", "LocalPort:                            9000")

OUTBOUND = GOOD.replace("Direction:                            In", "Direction:                            Out")

UDP = GOOD.replace("Protocol:                             TCP", "Protocol:                             UDP")

DENIED = GOOD.replace("Action:                               Allow", "Action:                               Block")

DISABLED = GOOD.replace("Enabled:                              Yes", "Enabled:                              No")

ANY_PORT = GOOD.replace("LocalPort:                            8767", "LocalPort:                            Any")


def test_a_correct_rule_counts() -> None:
    assert _rule_covers_port(GOOD, 8767) is True


def test_a_rule_for_another_port_does_not_count() -> None:
    # This is the false pass the review found: same name, right plugin, wrong port.
    assert _rule_covers_port(OTHER_PORT, 8767) is False


def test_an_outbound_rule_does_not_count() -> None:
    assert _rule_covers_port(OUTBOUND, 8767) is False


def test_a_udp_rule_does_not_count() -> None:
    assert _rule_covers_port(UDP, 8767) is False


def test_a_block_rule_does_not_count() -> None:
    assert _rule_covers_port(DENIED, 8767) is False


def test_a_disabled_rule_does_not_count() -> None:
    assert _rule_covers_port(DISABLED, 8767) is False


def test_an_any_port_rule_counts() -> None:
    assert _rule_covers_port(ANY_PORT, 8767) is True


def test_no_rules_at_all_is_false() -> None:
    assert _rule_covers_port("No rules match the specified criteria.", 8767) is False


def test_a_second_good_rule_is_found_even_when_the_first_is_wrong() -> None:
    # netsh prints one block per rule; the answer must come from any block that fits, not the first.
    assert _rule_covers_port(OTHER_PORT + "\n" + GOOD, 8767) is True
