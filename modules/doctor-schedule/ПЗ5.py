"""Самостоятельный консольный запуск модуля врача"""

from doctor_schedule import (DEMO_APPOINTMENTS, PATIENTS, ScheduleError,
                             get_patient_card, get_schedule)


def main():
    actor = {"role": "doctor", "doctor_id": 1}
    print("Учебный сеанс врача №1")
    print("Пример даты с записями: 2027-01-12")
    while True:
        date = input("Дата или 0 для выхода: ").strip()
        if date == "0":
            break
        try:
            rows = get_schedule(1, date, DEMO_APPOINTMENTS, actor)
            if not rows:
                print("На выбранную дату пациенты не записаны")
                continue
            for row in rows:
                print(f"{row['time']} - пациент {row['patient_id']}, запись {row['appointment_id']}")
            patient = input("Идентификатор пациента или 0 для другой даты: ").strip()
            if patient == "0":
                continue
            if not patient.isdecimal():
                print("Введите целочисленный идентификатор пациента")
                continue
            card = get_patient_card(1, int(patient), date, DEMO_APPOINTMENTS, PATIENTS, actor)
            for key, value in card.items():
                print(f"{key}: {value}")
        except ScheduleError as error:
            print(error.message)


if __name__ == "__main__":
    main()
