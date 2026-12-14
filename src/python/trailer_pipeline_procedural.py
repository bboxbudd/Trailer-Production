"""Процедурная реализация алгоритмов автоматизации производства
игровых трейлеров (этап 3 учебной практики).
"""

from datetime import date


def build_platform_profiles() -> dict[str, dict]:
    """Возвращает справочник технических профилей цифровых площадок."""
    return {
        "Steam": {
            "min_width": 1920,
            "min_height": 1080,
            "allowed_fps": (30, 60),
            "min_bitrate_kbps": 5000,
            "video_codecs": ("H.264", "H.265"),
            "audio_codecs": ("AAC",),
            "min_lufs": -16.0,
            "max_lufs": -14.0,
            "max_true_peak_db": -1.0,
            "max_duration_sec": 180,
        },
        "VK Play": {
            "min_width": 1920,
            "min_height": 1080,
            "allowed_fps": (30, 60),
            "min_bitrate_kbps": 8000,
            "video_codecs": ("H.264", "H.265"),
            "audio_codecs": ("AAC",),
            "min_lufs": -16.0,
            "max_lufs": -14.0,
            "max_true_peak_db": -1.0,
            "max_duration_sec": 300,
        },
        "YouTube": {
            "min_width": 1920,
            "min_height": 1080,
            "allowed_fps": (30, 60),
            "min_bitrate_kbps": 8000,
            "video_codecs": ("H.264", "H.265", "VP9", "AV1"),
            "audio_codecs": ("AAC", "PCM"),
            "min_lufs": -15.0,
            "max_lufs": -13.0,
            "max_true_peak_db": -1.0,
            "max_duration_sec": 600,
        },
        "Social_9x16": {
            "min_width": 1080,
            "min_height": 1920,
            "allowed_fps": (30, 60),
            "min_bitrate_kbps": 5000,
            "video_codecs": ("H.264",),
            "audio_codecs": ("AAC",),
            "min_lufs": -16.0,
            "max_lufs": -14.0,
            "max_true_peak_db": -1.0,
            "max_duration_sec": 30,
        },
    }


def check_video_params(artifact: dict, profile: dict) -> list[str]:
    """Проверяет видеопараметры артефакта по профилю площадки."""
    errors = []
    if (
        artifact["width"] < profile["min_width"]
        or artifact["height"] < profile["min_height"]
    ):
        errors.append(
            f"Разрешение {artifact['width']}x{artifact['height']} ниже "
            f"{profile['min_width']}x{profile['min_height']}"
        )
    if artifact["fps"] not in profile["allowed_fps"]:
        errors.append(f"Недопустимая частота кадров: {artifact['fps']} fps")
    if artifact["bitrate_kbps"] < profile["min_bitrate_kbps"]:
        errors.append(
            f"Битрейт {artifact['bitrate_kbps']} кбит/с ниже "
            f"{profile['min_bitrate_kbps']} кбит/с"
        )
    if artifact["video_codec"] not in profile["video_codecs"]:
        errors.append(f"Неподдерживаемый видеокодек: {artifact['video_codec']}")
    if artifact["duration_sec"] > profile["max_duration_sec"]:
        errors.append(
            f"Длительность {artifact['duration_sec']} с превышает "
            f"лимит {profile['max_duration_sec']} с"
        )
    return errors


def check_audio_params(artifact: dict, profile: dict) -> list[str]:
    """Проверяет аудиопараметры артефакта по профилю площадки."""
    errors = []
    if artifact["audio_codec"] not in profile["audio_codecs"]:
        errors.append(f"Неподдерживаемый аудиокодек: {artifact['audio_codec']}")
    lufs = artifact["lufs"]
    if not (profile["min_lufs"] <= lufs <= profile["max_lufs"]):
        errors.append(
            f"Громкость {lufs} LUFS вне диапазона "
            f"[{profile['min_lufs']}; {profile['max_lufs']}] LUFS"
        )
    if artifact["true_peak_db"] > profile["max_true_peak_db"]:
        errors.append(
            f"Истинный пик {artifact['true_peak_db']} дБТР "
            f"превышает {profile['max_true_peak_db']} дБТР"
        )
    return errors


def validate_artifact(artifact: dict, profiles: dict[str, dict]) -> dict:
    """Алгоритм 1: валидация видеоартефакта под требования площадки."""
    platform = artifact["platform"]
    if platform not in profiles:
        return {
            "artifact_id": artifact["artifact_id"],
            "platform": platform,
            "passed": False,
            "errors": [f"Неизвестный профиль площадки: {platform}"],
        }
    profile = profiles[platform]
    errors = check_video_params(artifact, profile)
    errors.extend(check_audio_params(artifact, profile))
    return {
        "artifact_id": artifact["artifact_id"],
        "platform": platform,
        "passed": len(errors) == 0,
        "errors": errors,
    }


def classify_risk(
    overdue_gates: int,
    days_left: int,
    total_revisions: int,
) -> str:
    """Определяет уровень риска срыва сроков проекта."""
    if overdue_gates > 0 or days_left < 3:
        return "HIGH"
    if total_revisions >= 4 or days_left <= 7:
        return "MEDIUM"
    return "LOW"


def analyze_trailer_schedule(
    order: dict,
    gates: list[dict],
    current_date: date,
) -> dict:
    """Алгоритм 2: анализ прогресса по точкам согласования и просрочек."""
    approved = 0
    overdue = 0
    revisions = 0
    for gate in gates:
        revisions += gate["revision_count"]
        if gate["decision_status"] == "APPROVED":
            approved += 1
        elif gate["planned_date"] < current_date:
            overdue += 1
    total_gates = len(gates)
    progress_pct = (
        round((approved / total_gates) * 100.0, 1) if total_gates else 0.0
    )
    days_left = (order["deadline_date"] - current_date).days
    risk = classify_risk(overdue, days_left, revisions)
    return {
        "trailer_id": order["trailer_id"],
        "title": order["title"],
        "progress_pct": progress_pct,
        "approved_gates": approved,
        "total_gates": total_gates,
        "overdue_gates": overdue,
        "total_revisions": revisions,
        "days_left": days_left,
        "risk": risk,
        "budget_rub": order["budget_rub"],
    }


def prioritize_orders(
    summaries: list[dict],
    min_risk: str | None = None,
) -> list[dict]:
    """Алгоритм 3: фильтрация и сортировка проектов по приоритету."""
    risk_rank = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    filtered = summaries
    if min_risk is not None:
        threshold = risk_rank[min_risk]
        filtered = [s for s in summaries if risk_rank[s["risk"]] <= threshold]
    return sorted(
        filtered,
        key=lambda item: (
            risk_rank[item["risk"]],
            item["days_left"],
            -item["budget_rub"],
        ),
    )


def build_sample_artifacts() -> list[dict]:
    """Формирует контрольный набор видеоартефактов для проверки."""
    return [
        {
            "artifact_id": "ART-101",
            "platform": "Steam",
            "width": 1920,
            "height": 1080,
            "fps": 60,
            "bitrate_kbps": 12000,
            "video_codec": "H.264",
            "audio_codec": "AAC",
            "lufs": -14.5,
            "true_peak_db": -1.2,
            "duration_sec": 95,
        },
        {
            "artifact_id": "ART-102",
            "platform": "VK Play",
            "width": 1280,
            "height": 720,
            "fps": 25,
            "bitrate_kbps": 4200,
            "video_codec": "H.264",
            "audio_codec": "AAC",
            "lufs": -11.0,
            "true_peak_db": -0.3,
            "duration_sec": 110,
        },
        {
            "artifact_id": "ART-103",
            "platform": "Social_9x16",
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "bitrate_kbps": 6500,
            "video_codec": "H.264",
            "audio_codec": "AAC",
            "lufs": -15.0,
            "true_peak_db": -1.5,
            "duration_sec": 28,
        },
    ]


def build_sample_orders() -> list[tuple[dict, list[dict]]]:
    """Формирует контрольный набор заказов и точек согласования."""
    return [
        (
            {
                "trailer_id": "TR-01",
                "title": "Cyber Frontier (Gameplay)",
                "deadline_date": date(2026, 10, 25),
                "budget_rub": 450000,
            },
            [
                {
                    "gate_number": 1,
                    "planned_date": date(2026, 10, 2),
                    "revision_count": 0,
                    "decision_status": "APPROVED",
                },
                {
                    "gate_number": 2,
                    "planned_date": date(2026, 10, 8),
                    "revision_count": 1,
                    "decision_status": "APPROVED",
                },
                {
                    "gate_number": 3,
                    "planned_date": date(2026, 10, 15),
                    "revision_count": 2,
                    "decision_status": "IN_PROGRESS",
                },
                {
                    "gate_number": 4,
                    "planned_date": date(2026, 10, 21),
                    "revision_count": 0,
                    "decision_status": "PENDING",
                },
                {
                    "gate_number": 5,
                    "planned_date": date(2026, 10, 24),
                    "revision_count": 0,
                    "decision_status": "PENDING",
                },
            ],
        ),
        (
            {
                "trailer_id": "TR-02",
                "title": "Nordic Echoes (Teaser)",
                "deadline_date": date(2026, 11, 5),
                "budget_rub": 280000,
            },
            [
                {
                    "gate_number": 1,
                    "planned_date": date(2026, 10, 10),
                    "revision_count": 0,
                    "decision_status": "APPROVED",
                },
                {
                    "gate_number": 2,
                    "planned_date": date(2026, 10, 18),
                    "revision_count": 1,
                    "decision_status": "APPROVED",
                },
                {
                    "gate_number": 3,
                    "planned_date": date(2026, 10, 26),
                    "revision_count": 0,
                    "decision_status": "IN_PROGRESS",
                },
                {
                    "gate_number": 4,
                    "planned_date": date(2026, 10, 31),
                    "revision_count": 0,
                    "decision_status": "PENDING",
                },
                {
                    "gate_number": 5,
                    "planned_date": date(2026, 11, 4),
                    "revision_count": 0,
                    "decision_status": "PENDING",
                },
            ],
        ),
        (
            {
                "trailer_id": "TR-03",
                "title": "Iron Bastion (DLC Update)",
                "deadline_date": date(2026, 10, 26),
                "budget_rub": 620000,
            },
            [
                {
                    "gate_number": 1,
                    "planned_date": date(2026, 10, 1),
                    "revision_count": 1,
                    "decision_status": "APPROVED",
                },
                {
                    "gate_number": 2,
                    "planned_date": date(2026, 10, 7),
                    "revision_count": 2,
                    "decision_status": "APPROVED",
                },
                {
                    "gate_number": 3,
                    "planned_date": date(2026, 10, 14),
                    "revision_count": 2,
                    "decision_status": "APPROVED",
                },
                {
                    "gate_number": 4,
                    "planned_date": date(2026, 10, 22),
                    "revision_count": 0,
                    "decision_status": "IN_PROGRESS",
                },
                {
                    "gate_number": 5,
                    "planned_date": date(2026, 10, 25),
                    "revision_count": 0,
                    "decision_status": "PENDING",
                },
            ],
        ),
    ]


def run_demo() -> None:
    """Демонстрация работы всех трёх алгоритмов на контрольных данных."""
    profiles = build_platform_profiles()
    artifacts = build_sample_artifacts()

    print("=== Проверка видеоартефактов (Алгоритм 1) ===")
    for art in artifacts:
        res = validate_artifact(art, profiles)
        status = "OK" if res["passed"] else "FAIL"
        print(f"{res['artifact_id']} [{res['platform']}]: {status}")
        for err in res["errors"]:
            print(f"  - {err}")

    today = date(2026, 10, 20)
    orders_with_gates = build_sample_orders()
    summaries = [
        analyze_trailer_schedule(order, gates, today)
        for order, gates in orders_with_gates
    ]
    prioritized = prioritize_orders(summaries)

    print("\n=== Приоритизация проектов (Алгоритмы 2 и 3) ===")
    for item in prioritized:
        print(
            f"{item['trailer_id']} | {item['title']} | "
            f"Готовность: {item['progress_pct']}% | "
            f"Просрочено ТС: {item['overdue_gates']} | "
            f"До дедлайна: {item['days_left']} дн. | Риск: {item['risk']}"
        )


if __name__ == "__main__":
    run_demo()
