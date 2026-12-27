import pytest
from demo import service_for
from queries import Refused

def test_guards(tmp_path):
    s = service_for(tmp_path, {"1111": range(20), "2222": range(21), "5555": [1], "6666": range(95)})
    assert s.diagnosis("1111") == 20
    assert s.diagnosis("1111") == 20  # repeating a query reveals nothing new
    for code in ["2222", "5555", "6666", "1111' OR 1=1"]:
        with pytest.raises(Refused):
            s.diagnosis(code)

def test_three_query_partition_attack_is_refused(tmp_path):
    s = service_for(tmp_path, {
        "1111": range(20),
        "3333": range(20, 40),
        "4444": range(41),
    })
    assert s.diagnosis("1111") == 20
    assert s.diagnosis("3333") == 20

    with pytest.raises(Refused, match="refused to protect patient privacy"):
        s.diagnosis("4444")
