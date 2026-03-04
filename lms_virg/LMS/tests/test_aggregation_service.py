from app.services.aggregation_service import AggregationService


def test_calculate_rating_metrics_all_same() -> None:
    service = AggregationService()

    result = service.calculate_rating_metrics([5, 5, 5, 5])

    assert result["total_responses"] == 4
    assert result["average_rating"] == 5.0
    assert result["rating_distribution"] == {"1": 0, "2": 0, "3": 0, "4": 0, "5": 4}
    assert result["rating_percentages"] == {
        "1": 0.0,
        "2": 0.0,
        "3": 0.0,
        "4": 0.0,
        "5": 100.0,
    }


def test_calculate_rating_metrics_no_ratings() -> None:
    service = AggregationService()

    result = service.calculate_rating_metrics([])

    assert result["total_responses"] == 0
    assert result["average_rating"] == 0.0
    assert result["rating_distribution"] == {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}
    assert result["rating_percentages"] == {
        "1": 0.0,
        "2": 0.0,
        "3": 0.0,
        "4": 0.0,
        "5": 0.0,
    }


def test_validate_threshold_exactly_five() -> None:
    service = AggregationService()

    assert service.validate_threshold(5) is None


def test_calculate_rating_metrics_mixed_ratings() -> None:
    service = AggregationService()

    result = service.calculate_rating_metrics([1, 2, 3, 4, 5, 5, 3])

    assert result["total_responses"] == 7
    assert result["average_rating"] == 3.29
    assert result["rating_distribution"] == {"1": 1, "2": 1, "3": 2, "4": 1, "5": 2}
    assert result["rating_percentages"] == {
        "1": 14.29,
        "2": 14.29,
        "3": 28.57,
        "4": 14.29,
        "5": 28.57,
    }


def test_calculate_closed_answer_stats_empty() -> None:
    service = AggregationService()

    assert service.calculate_closed_answer_stats([]) == {}


def test_calculate_closed_answer_stats_tie_case() -> None:
    service = AggregationService()

    closed_answers = [
        {"question_id": "Q1", "type": "single_choice", "selected_option": "Yes"},
        {"question_id": "Q1", "type": "single_choice", "selected_option": "No"},
        {"question_id": "Q1", "type": "single_choice", "selected_option": "Yes"},
        {"question_id": "Q1", "type": "single_choice", "selected_option": "No"},
        {"question_id": "Q2", "type": "multiple_choice", "selected_option": ["Fast", "Clear"]},
        {"question_id": "Q2", "type": "multiple_choice", "selected_option": ["Clear", "Useful"]},
    ]

    result = service.calculate_closed_answer_stats(closed_answers)

    assert result["Q1"]["total_responses"] == 4
    assert result["Q1"]["option_stats"]["No"]["frequency"] == 2
    assert result["Q1"]["option_stats"]["Yes"]["frequency"] == 2
    assert result["Q1"]["most_selected_option"] == ["No", "Yes"]

    assert result["Q2"]["total_responses"] == 2
    assert result["Q2"]["option_stats"]["Clear"]["frequency"] == 2
    assert result["Q2"]["most_selected_option"] == "Clear"
