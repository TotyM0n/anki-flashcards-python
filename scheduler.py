from datetime import datetime, timezone
from fsrs import Scheduler, Card, Rating

scheduler = Scheduler()

def create_new_card() -> dict:
    card = Card()
    return {
        "due_date": card.due.isoformat(),
        "fsrs_data": card.to_json()
    }

def process_review(fsrs_data_json: str, rating_number: int, retention: float = 0.90) -> dict:
    custom_scheduler = Scheduler(desired_retention=retention)
    card = Card.from_json(fsrs_data_json)
    rating = Rating(rating_number)

    updated_card, _ = custom_scheduler.review_card(card, rating)

    return {
        "due_date": updated_card.due.isoformat(),
        "fsrs_data": updated_card.to_json()
    }

def get_next_intervals(fsrs_data_json: str, retention: float = 0.90) -> dict[int, str]:
    custom_scheduler = Scheduler(desired_retention=retention)
    card = Card.from_json(fsrs_data_json)
    now = datetime.now(timezone.utc)
    intervals = {}

    for r_val in (1, 2, 3, 4):
        preview_card, _ = custom_scheduler.review_card(card, Rating(r_val), now)
        diff_seconds = max(0, (preview_card.due - now).total_seconds())

        if diff_seconds < 3600:
            mins = max(1, round(diff_seconds / 60))
            intervals[r_val] = f"{mins}м"
        elif diff_seconds < 86400:
            hours = round(diff_seconds / 3600)
            intervals[r_val] = f"{hours}ч"
        else:
            days = round(diff_seconds / 86400)
            intervals[r_val] = f"{days}д"

    return intervals


if __name__ == "__main__":
    new_card_info = create_new_card()
    print("Новая карточка создана. Показать:", new_card_info["due_date"])

    reviewed = process_review(new_card_info["fsrs_data"], 3)
    print("После оценки 'Хорошо' следующий показ:", reviewed["due_date"])