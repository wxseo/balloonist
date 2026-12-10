from app.spatial_association import candidates_from_lines


def test_leader_candidate_attaches_near_box_and_uses_far_endpoint_as_anchor() -> None:
    candidates = candidates_from_lines(
        [[100, 60, 220, 160], [600, 400, 700, 450]],
        width=1000,
        height=500,
        annotation_bbox=[90, 40, 150, 80],
    )

    assert len(candidates) == 1
    assert candidates[0]["path"][0] == [100, 60]
    assert candidates[0]["point"] == [220, 160]
    assert 0 <= candidates[0]["score"] <= 1


def test_leader_candidates_dedupe_nearby_arrow_endpoints() -> None:
    candidates = candidates_from_lines(
        [[100, 60, 220, 160], [102, 62, 224, 164]],
        width=1000,
        height=500,
        annotation_bbox=[90, 40, 150, 80],
    )

    assert len(candidates) == 1
