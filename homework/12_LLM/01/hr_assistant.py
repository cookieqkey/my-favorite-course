"""
HR assistant: разбор резюме, фильтрация кандидатов, сравнение моделей Groq,
разбор вакансий и подбор кандидатов.

Установка:
    pip install requests urllib3 python-dotenv groq

Файл .env рядом со скриптом:
    GIGACHAT_API_KEY=ваш_ключ_GigaChat
    GROQ_API_KEY=ваш_ключ_Groq   # нужен только для раздела 6

Запуск:
    python hr_assistant.py

Основная обработка резюме и вакансий выполняется через GigaChat API.
Сравнение моделей в разделе 6 — через Groq, как предусмотрено заданием.
"""

import json
import os
import re
import time
from statistics import mean

import requests
import urllib3
from dotenv import load_dotenv

try:
    from groq import Groq
except ImportError:
    Groq = None


# ---------------------------------------------------------------------------
# 1. Настройки и подключение
# ---------------------------------------------------------------------------

load_dotenv()

GIGACHAT_API_KEY = os.getenv("GIGACHAT_API_KEY") or os.getenv("my-little-api-key")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

GIGACHAT_MODEL = "GigaChat-4-708B-A41B"
GIGACHAT_URL = "https://api.aistudio.giga.chat/v1/chat/completions"

# Отключение проверки SSL оставлено как в исходном скрипте — только для тестов.
# Для постоянного использования рекомендуется verify=True.
VERIFY_SSL = False
if not VERIFY_SSL:
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

if not GIGACHAT_API_KEY:
    raise RuntimeError(
        "Не найден GIGACHAT_API_KEY. Добавьте ключ в .env "
        "или задайте переменную окружения."
    )

groq_client = None
if GROQ_API_KEY and Groq is not None:
    groq_client = Groq(api_key=GROQ_API_KEY)


# ---------------------------------------------------------------------------
# Общая функция вызова GigaChat
# ---------------------------------------------------------------------------

def ask_gigachat(messages: list, model: str = GIGACHAT_MODEL,
                 temperature: float = 0.2, max_tokens: int = 1200) -> str:
    """Отправляет запрос в GigaChat и возвращает текст ответа."""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Bearer {GIGACHAT_API_KEY}",
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
    }

    response = requests.post(
        GIGACHAT_URL,
        headers=headers,
        json=payload,
        verify=VERIFY_SSL,
        timeout=120,
    )
    response.raise_for_status()

    result = response.json()
    try:
        return result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError(f"Неожиданный формат ответа GigaChat: {result}") from exc


def ask_gigachat_json(system_prompt: str, user_prompt: str) -> dict:
    """Запрашивает JSON у GigaChat, проверяет и возвращает словарь."""
    raw = ask_gigachat([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ])
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Модель вернула некорректный JSON: {raw}") from exc

    if not isinstance(data, dict):
        raise ValueError("Ожидался JSON-объект.")
    return data


# ---------------------------------------------------------------------------
# 2–3. Извлечение структурированных данных из одного резюме
# ---------------------------------------------------------------------------

RESUME_SCHEMA = {
    "name": "string или null",
    "experience_years": "number",
    "skills": ["string"],
    "target_position": "string или null",
    "salary_from": "number или null",
    "work_format": "string",
}

RESUME_SYSTEM_PROMPT = f"""
Ты — HR-ассистент. Извлекай сведения из резюме и возвращай только JSON.
Строго соблюдай схему:
{json.dumps(RESUME_SCHEMA, ensure_ascii=False)}

Правила:
- experience_years — число лет коммерческого/профессионального опыта; если
  опыта нет или он не указан, верни 0.
- skills — массив конкретных технологий и профессиональных навыков.
- salary_from — только число в рублях без пробелов, валюты и текста;
  если зарплата не указана, верни null.
- work_format — нормализуй к одному из значений: "удалёнка", "гибрид",
  "офис", "не указан" или кратко перечисли варианты, если их несколько.
- Не додумывай отсутствующие факты. Не добавляй текст вне JSON.
"""


def parse_resume(resume_text: str) -> dict | None:
    """Преобразует текст резюме в словарь фиксированной схемы."""
    try:
        data = ask_gigachat_json(
            RESUME_SYSTEM_PROMPT,
            f"Извлеки данные из следующего резюме:\n{resume_text}",
        )

        # Нормализация: гарантируем наличие всех ключей, используемых далее.
        normalized = {
            "name": data.get("name"),
            "experience_years": data.get("experience_years", 0),
            "skills": data.get("skills") or [],
            "target_position": data.get("target_position"),
            "salary_from": data.get("salary_from"),
            "work_format": data.get("work_format") or "не указан",
        }

        normalized["experience_years"] = float(normalized["experience_years"] or 0)
        normalized["skills"] = [
            str(skill).strip() for skill in normalized["skills"] if str(skill).strip()
        ]
        if normalized["salary_from"] is not None:
            normalized["salary_from"] = int(
                re.sub(r"\D", "", str(normalized["salary_from"]))
            )
        return normalized

    except (requests.exceptions.RequestException, ValueError, TypeError, KeyError) as exc:
        print(f"Ошибка разбора резюме: {exc}")
        return None


# ---------------------------------------------------------------------------
# 4. Пайплайн: обработка нескольких резюме
# ---------------------------------------------------------------------------

resumes = [
    """
    Иван Петров, 32 года. 7 лет в разработке игр на Unity и C#.
    Делал мобильные игры для iOS/Android, есть опыт с Blender.
    Ищу Lead Game Developer, готов к офису в Москве. Зарплата от 250 000.
    """,
    """
    Мария Иванова. Data Scientist с опытом 3 года.
    Стек: Python, pandas, scikit-learn, PyTorch, SQL.
    Работала в e-commerce над рекомендательными системами.
    Хочу ML Engineer, только удалёнка, зарплата не принципиальна.
    """,
    """
    Дмитрий Козлов, 25 лет, junior frontend. Знаю React, TypeScript, CSS.
    Полгода коммерческого опыта в веб-студии. Ищу работу в продуктовой компании.
    Рассматриваю от 120 000, гибрид или удалёнка.
    """,
    """
    Екатерина Смирнова, 29 лет. DevOps-инженер, 5 лет опыта.
    Умею: Kubernetes, Docker, Terraform, AWS, CI/CD (GitLab, GitHub Actions).
    Работала в банковском секторе, есть опыт с highload-системами.
    Ищу Senior DevOps, удалёнка обязательно. Зарплата от 300 000.
    """,
    """
    Алексей Новиков, 35 лет. Fullstack-разработчик, 10 лет опыта.
    Стек: Python (Django, FastAPI), Vue.js, PostgreSQL, Redis, Docker.
    Последние 3 года — тимлид команды из 6 человек в SaaS-компании.
    Рассматриваю роль Engineering Manager или Staff Engineer. От 400 000, гибрид.
    """,
    """
    Юлия Белова. QA Engineer, 4 года в тестировании.
    Автотесты на Python (pytest, Selenium, Playwright), API-тестирование
    (Postman, requests). Опыт в agile-командах, знакома с нагрузочным
    тестированием (Locust). Ищу Middle/Senior QA, гибрид, зарплата от 180 000.
    """,
    """
    Сергей Орлов, 27 лет. Android-разработчик, 3 года опыта.
    Kotlin, Jetpack Compose, Room, Retrofit, Coroutines.
    Публиковал 2 приложения в Google Play. Немного знаю iOS (Swift).
    Ищу Middle Android Developer в продуктовую компанию.
    Только удалёнка. Зарплата от 210 000.
    """,
    # Резюме из исходного скрипта пользователя
    """
    Привет! Меня зовут Анна Соколова, мне 28 лет. Последние 4 года работаю
    бэкенд-разработчиком в финтех-компании. Основной стек: Python, FastAPI,
    PostgreSQL, Redis. Есть опыт с Docker и Kubernetes. Закончила МГТУ
    им. Баумана по специальности «Прикладная математика». Ищу позицию
    Senior Python Developer с зарплатой от 300 000 рублей.
    Готова к удалённой работе или гибриду.
    """,
]


def run_resume_pipeline(resume_texts: list[str]) -> list[dict]:
    """Последовательно обрабатывает список резюме."""
    parsed_results = []

    for index, resume in enumerate(resume_texts, 1):
        print(f"Обрабатываю резюме {index}/{len(resume_texts)}...")
        parsed = parse_resume(resume)
        if parsed:
            parsed_results.append(parsed)
        # Небольшая пауза между запросами.
        time.sleep(0.3)

    print(f"\nОбработано: {len(parsed_results)} из {len(resume_texts)} резюме")
    for candidate in parsed_results:
        salary = candidate["salary_from"]
        salary_text = f"{salary:,}".replace(",", " ") + " руб." if salary else "не указана"
        print(
            f"• {candidate['name']} | {candidate['target_position']} | "
            f"опыт {candidate['experience_years']:g} лет | зарплата: {salary_text}"
        )
    return parsed_results


# ---------------------------------------------------------------------------
# 5. Пять фильтров и анализ кандидатов
# ---------------------------------------------------------------------------

def run_candidate_filters(results: list[dict]) -> None:
    """Выполняет все пять заданий раздела 5."""

    # 1. Удалёнщики-синьоры: удалённый формат и опыт от 4 лет.
    remote_seniors = [
        r for r in results
        if "удал" in str(r.get("work_format", "")).lower()
        and float(r.get("experience_years") or 0) >= 4
    ]

    # 2. Бюджетный найм: ожидания до 230 000 или зарплата не указана.
    budget_candidates = [
        r for r in results
        if r.get("salary_from") is None or r["salary_from"] <= 230_000
    ]

    # 3. Кандидаты, у которых среди навыков есть Python.
    python_candidates = [
        r for r in results
        if any("python" in skill.lower() for skill in r.get("skills", []))
    ]

    # 4. Три наиболее опытных кандидата.
    top_three = sorted(
        results,
        key=lambda r: float(r.get("experience_years") or 0),
        reverse=True,
    )[:3]

    # 5. Статистика зарплат только по кандидатам с указанным значением.
    salaries = [
        r["salary_from"] for r in results
        if r.get("salary_from") is not None
    ]

    def print_candidates(title: str, candidates: list[dict]) -> None:
        print(f"\n{title}: {len(candidates)}")
        for candidate in candidates:
            print(
                f"  • {candidate.get('name')}: "
                f"{candidate.get('target_position')}, "
                f"опыт {float(candidate.get('experience_years') or 0):g} лет"
            )

    print("\n" + "=" * 60)
    print("РАЗДЕЛ 5. ФИЛЬТРАЦИЯ КАНДИДАТОВ")
    print("=" * 60)

    print_candidates("1. Удалёнщики-синьоры (удалёнка, опыт 4+ лет)", remote_seniors)
    print_candidates("2. Бюджетный найм (до 230 000 или без зарплаты)", budget_candidates)
    print_candidates("3. Кандидаты со знанием Python", python_candidates)
    print_candidates("4. Топ-3 по опыту", top_three)

    print("\n5. Статистика зарплат:")
    if salaries:
        print(f"  Средняя: {mean(salaries):,.0f} руб.".replace(",", " "))
        print(f"  Минимальная: {min(salaries):,} руб.".replace(",", " "))
        print(f"  Максимальная: {max(salaries):,} руб.".replace(",", " "))
    else:
        print("  Нет кандидатов с указанной зарплатой.")


# ---------------------------------------------------------------------------
# 6. Сравнение моделей Groq
# ---------------------------------------------------------------------------

COMPARISON_SYSTEM_PROMPT = """
Ты — HR-ассистент. Извлекай данные из резюме и возвращай строго JSON.
Поля JSON:
{
  "name": "string или null",
  "experience_years": "number",
  "skills": ["string"],
  "target_position": "string или null",
  "salary_from": "number или null",
  "work_format": "string"
}
Не добавляй пояснения вне JSON. Не придумывай отсутствующие данные.
"""

TEST_RESUME = """
Андрей Захаров, 31 год. Backend-разработчик, 6 лет опыта.
Основной стек: Go, Python, gRPC, Kafka, PostgreSQL, Kubernetes.
Строил высоконагруженные сервисы в финтех и логистике.
Ищу Senior/Lead Backend Engineer. Удалёнка, зарплата от 380 000.
"""

# Модели из исходного ноутбука llama-3.1-8b-instant, llama-3.3-70b-versatile,
# gemma2-9b-it и mixtral-8x7b-32768 уже выведены из эксплуатации Groq.
# Используем актуальные идентификаторы из документации Groq.
MODELS_TO_COMPARE = [
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
]


def compare_groq_models() -> list[dict]:
    """Сравнивает доступные модели Groq по времени, скорости и числу навыков."""
    if groq_client is None:
        print(
            "\nРаздел 6 пропущен: для сравнения моделей установите пакет groq "
            "и задайте GROQ_API_KEY в .env."
        )
        return []

    comparison_results = []

    for model_name in MODELS_TO_COMPARE:
        try:
            start = time.perf_counter()
            response = groq_client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": COMPARISON_SYSTEM_PROMPT},
                    {"role": "user", "content": f"Обработай резюме:\n{TEST_RESUME}"},
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            elapsed = time.perf_counter() - start

            parsed = json.loads(response.choices[0].message.content)
            usage = response.usage
            completion_tokens = getattr(usage, "completion_tokens", 0) or 0
            total_tokens = getattr(usage, "total_tokens", 0) or 0
            tokens_per_sec = completion_tokens / elapsed if elapsed > 0 else 0

            comparison_results.append({
                "model": model_name,
                "time_sec": elapsed,
                "total_tokens": total_tokens,
                "completion_tokens": completion_tokens,
                "tokens_per_sec": tokens_per_sec,
                "skills_found": len(parsed.get("skills", [])),
                "parsed": parsed,
            })
            print(
                f"OK {model_name}: {elapsed:.2f} с, "
                f"{total_tokens} токенов, {tokens_per_sec:.1f} ток/с"
            )
        except Exception as exc:
            print(f"ОШИБКА {model_name}: {exc}")
        time.sleep(1)

    print("\nСРАВНЕНИЕ МОДЕЛЕЙ")
    print(f"{'Модель':<30} {'Время':>10} {'Ток/с':>10} {'Навыков':>10}")
    print("-" * 65)
    for row in comparison_results:
        print(
            f"{row['model']:<30} {row['time_sec']:>9.2f}с "
            f"{row['tokens_per_sec']:>10.1f} {row['skills_found']:>10}"
        )

    if comparison_results:
        fastest_time = min(comparison_results, key=lambda x: x["time_sec"])
        fastest_tps = max(comparison_results, key=lambda x: x["tokens_per_sec"])
        print("\nАНАЛИТИЧЕСКИЕ ОТВЕТЫ ПО ФАКТИЧЕСКОМУ ЗАПУСКУ")
        print(f"1. Минимальное время ответа: {fastest_time['model']} "
              f"({fastest_time['time_sec']:.2f} с).")
        print(f"   Максимальная скорость генерации: {fastest_tps['model']} "
              f"({fastest_tps['tokens_per_sec']:.1f} ток/с).")

        skill_counts = {r["model"]: r["skills_found"] for r in comparison_results}
        print(f"2. Количество извлечённых навыков: {skill_counts}.")
        if len(set(skill_counts.values())) == 1:
            print("   В этом запуске все модели извлекли одинаковое число навыков.")
        else:
            print("   В этом запуске число навыков различается между моделями.")

        print(
            "3. Более крупную модель (класс 70B/120B) разумно предпочесть, "
            "когда важнее качество сложного извлечения, понимание неоднозначного "
            "опыта, редких технологий и контекста, а задержка и стоимость менее критичны. "
            "Например, разбор большого резюме с несколькими ролями и противоречивыми "
            "датами работы. Для массовой первичной сортировки коротких резюме обычно "
            "достаточно быстрой компактной модели."
        )
    else:
        print(
            "\nАнализ сравнения не сформирован: нет успешных ответов моделей. "
            "Проверьте GROQ_API_KEY, доступность моделей и лимиты аккаунта."
        )

    return comparison_results


# ---------------------------------------------------------------------------
# Финальное задание. Парсер трёх тестовых вакансий
# ---------------------------------------------------------------------------

VACANCY_SCHEMA = {
    "position": "string",
    "company": "string или null",
    "required_skills": ["string"],
    "nice_to_have": ["string"],
    "experience_required": "string или null",
    "salary_to": "number или null",
    "work_format": "офис / удалёнка / гибрид / несколько вариантов",
}

VACANCY_SYSTEM_PROMPT = f"""
Ты — HR-ассистент, который извлекает сведения из текста вакансии.
Возвращай строго валидный JSON, без Markdown и пояснений.
Схема JSON:
{json.dumps(VACANCY_SCHEMA, ensure_ascii=False)}

Правила:
- position — название должности без лишних описаний.
- company — название компании, если оно прямо указано; иначе null.
- required_skills — только обязательные технологии и навыки.
- nice_to_have — желательные навыки, плюсы и дополнительные пожелания.
- Не включай стаж в список навыков.
- experience_required — формулировка стажа, например "5+ лет", "от 2 лет";
  если не указан, null.
- salary_to — верхняя граница зарплаты числом в рублях. Если указана вилка,
  верни верхнюю границу; если верхняя граница отсутствует, null.
- work_format — нормализуй к "офис", "удалёнка", "гибрид" или укажи сочетание,
  если работодатель предлагает несколько форматов.
- Если данных нет, используй null или пустой массив согласно типу поля.
"""


def parse_vacancy(text: str) -> dict | None:
    """Извлекает структурированные данные из текста вакансии."""
    try:
        data = ask_gigachat_json(
            VACANCY_SYSTEM_PROMPT,
            f"Разбери следующую вакансию:\n{text}",
        )

        result = {
            "position": data.get("position"),
            "company": data.get("company"),
            "required_skills": data.get("required_skills") or [],
            "nice_to_have": data.get("nice_to_have") or [],
            "experience_required": data.get("experience_required"),
            "salary_to": data.get("salary_to"),
            "work_format": data.get("work_format") or "не указан",
        }

        result["required_skills"] = [
            str(x).strip() for x in result["required_skills"] if str(x).strip()
        ]
        result["nice_to_have"] = [
            str(x).strip() for x in result["nice_to_have"] if str(x).strip()
        ]
        if result["salary_to"] is not None:
            digits = re.sub(r"\D", "", str(result["salary_to"]))
            result["salary_to"] = int(digits) if digits else None

        return result

    except (requests.exceptions.RequestException, ValueError, TypeError, KeyError) as exc:
        print(f"Ошибка разбора вакансии: {exc}")
        return None


# Три тестовые вакансии из задания.
vacancy_1 = """
Компания TechFlow ищет Senior Python Developer.
Обязательно: Python 5+ лет, FastAPI или Django, PostgreSQL, Docker.
Желательно: Kubernetes, опыт с микросервисами, Redis.
Условия: гибрид (Москва), зарплата до 400 000 рублей, ДМС.
"""

vacancy_2 = """
Ищем Middle Data Scientist в e-commerce стартап.
Требования: Python, pandas, scikit-learn, опыт построения ML-моделей от 2 лет.
Плюсом будет: PyTorch, опыт с рекомендательными системами, A/B-тесты.
Полная удалёнка, зарплата до 220 000. Команда 5 человек.
"""

vacancy_3 = """
Frontend Developer (React) — продуктовая компания в сфере EdTech.
Must have: React, TypeScript, REST API, опыт от 1 года.
Nice to have: Next.js, тестирование (Jest), Storybook.
Офис в СПб или удалёнка, вилка 150 000 – 200 000.
"""


def match_candidates(vacancy: dict, candidates: list[dict]) -> list[dict]:
    """Подбирает кандидатов при совпадении не менее двух обязательных навыков."""
    required = {
        skill.strip().lower()
        for skill in vacancy.get("required_skills", [])
        if isinstance(skill, str) and skill.strip()
    }

    matches = []
    for candidate in candidates:
        candidate_skills = {
            skill.strip().lower()
            for skill in candidate.get("skills", [])
            if isinstance(skill, str) and skill.strip()
        }
        matched = sorted(required.intersection(candidate_skills))
        if len(matched) >= 2:
            item = dict(candidate)
            item["matched_skills"] = matched
            matches.append(item)

    return sorted(matches, key=lambda x: len(x["matched_skills"]), reverse=True)


def run_vacancy_tests(results: list[dict]) -> None:
    print("\n" + "=" * 60)
    print("ФИНАЛЬНОЕ ЗАДАНИЕ. РАЗБОР ВАКАНСИЙ")
    print("=" * 60)

    parsed_vacancies = []
    for index, vacancy_text in enumerate([vacancy_1, vacancy_2, vacancy_3], 1):
        print(f"\nВакансия {index}")
        print("-" * 55)
        parsed = parse_vacancy(vacancy_text)
        parsed_vacancies.append(parsed)
        if parsed:
            print(json.dumps(parsed, ensure_ascii=False, indent=2))
            matches = match_candidates(parsed, results)
            print(f"Подходящих кандидатов (совпало минимум 2 навыка): {len(matches)}")
            for candidate in matches:
                print(
                    f"  • {candidate.get('name')}: "
                    f"{', '.join(candidate['matched_skills'])}"
                )

    return parsed_vacancies


# ---------------------------------------------------------------------------
# Запуск всех частей по порядку
# ---------------------------------------------------------------------------

def main() -> None:
    print("=" * 60)
    print("HR ASSISTANT")
    print(f"GigaChat model: {GIGACHAT_MODEL}")
    print("=" * 60)

    # Разделы 1–4: получение и обработка резюме.
    results = run_resume_pipeline(resumes)

    if not results:
        print("Нет успешно обработанных резюме. Проверьте подключение и API-ключ.")
        return

    # Раздел 5: пять фильтров.
    run_candidate_filters(results)

    # Раздел 6: сравнение моделей Groq (требуется отдельный GROQ_API_KEY).
    compare_groq_models()

    # Финальное задание: три тестовые вакансии и подбор кандидатов.
    run_vacancy_tests(results)


if __name__ == "__main__":
    main()
