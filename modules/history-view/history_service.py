"""History viewing logic for the university polyclinic coursework demo."""

from __future__ import annotations

from dataclasses import dataclass


class HistoryInputError(ValueError):
    """The patient ID is missing or invalid."""


class HistoryRetrievalError(RuntimeError):
    """History data could not be retrieved."""


@dataclass(frozen=True)
class Visit:
    visit_id: int
    date: str
    title: str
    details: str


class InMemoryHistoryRepository:
    """Fake, in-memory examples for coursework; no real patient data is used."""

    def __init__(self) -> None:
        self._visits = {
            101: [
                Visit(1, "2025-11-05", "Приём у терапевта", "Учебная запись: плановая консультация."),
                Visit(2, "2026-03-12", "Профилактическая консультация", "Учебная запись: повторный визит."),
            ],
            102: [],
        }

    def get_for_patient(self, patient_id: int, simulate_error: bool = False) -> list[Visit]:
        if simulate_error:
            raise HistoryRetrievalError("Не удалось получить историю. Попробуйте позже.")
        return list(self._visits.get(patient_id, []))

    def get_visit(self, patient_id: int, visit_id: int) -> Visit | None:
        for visit in self._visits.get(patient_id, []):
            if visit.visit_id == visit_id:
                return visit
        return None


def parse_patient_id(raw_value: object) -> int:
    try:
        patient_id = int(str(raw_value).strip())
    except (TypeError, ValueError):
        raise HistoryInputError("Введите целый числовой ID пациента.") from None
    if patient_id < 1:
        raise HistoryInputError("ID пациента должен быть не меньше 1.")
    return patient_id


class HistoryService:
    def __init__(self, repository: InMemoryHistoryRepository) -> None:
        self.repository = repository

    def get_history(self, raw_patient_id: object, simulate_error: bool = False) -> tuple[int, list[Visit]]:
        patient_id = parse_patient_id(raw_patient_id)
        visits = self.repository.get_for_patient(patient_id, simulate_error=simulate_error)
        return patient_id, visits

    def get_visit(self, raw_patient_id: object, raw_visit_id: object) -> tuple[int, Visit]:
        patient_id = parse_patient_id(raw_patient_id)
        try:
            visit_id = int(str(raw_visit_id).strip())
        except (TypeError, ValueError):
            raise HistoryInputError("Выберите обращение из списка.") from None
        visit = self.repository.get_visit(patient_id, visit_id)
        if visit is None:
            raise HistoryInputError("Выбранное обращение не найдено в истории этого пациента.")
        return patient_id, visit
