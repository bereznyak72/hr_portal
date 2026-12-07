#!/usr/bin/env python3
"""
Простой нагрузочный тест для HR-портала.
Запуск: python load_test.py
Требует запущенный сервер на http://localhost:8000
"""

import concurrent.futures
import time
import requests
from statistics import mean

BASE_URL = "http://localhost:8000"

def register_and_login(email, password):
    requests.post(f"{BASE_URL}/auth/register", json={"email": email, "password": password})
    resp = requests.post(f"{BASE_URL}/auth/login", data={"username": email, "password": password})
    return resp.json().get("access_token")

def list_vacancies(token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    start = time.time()
    resp = requests.get(f"{BASE_URL}/vacancies/", headers=headers)
    elapsed = (time.time() - start) * 1000
    return resp.status_code, elapsed

def main():
    print("Запуск нагрузочного теста (100 одновременных запросов на список вакансий)...")
    # Создаём несколько пользователей
    tokens = []
    for i in range(5):
        tok = register_and_login(f"loadtest{i}@test.com", "pass1234")
        if tok:
            tokens.append(tok)

    times = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=100) as executor:
        futures = [executor.submit(list_vacancies, tokens[i % len(tokens)] if tokens else None) for i in range(100)]
        for future in concurrent.futures.as_completed(futures):
            status, elapsed = future.result()
            if status == 200:
                times.append(elapsed)

    if times:
        print(f"Успешных запросов: {len(times)}/100")
        print(f"Среднее время отклика: {mean(times):.2f} мс")
        print(f"Максимальное: {max(times):.2f} мс")
        print(f"Минимальное: {min(times):.2f} мс")
        if mean(times) <= 300:
            print("✓ Требование ≤ 300 мс выполнено")
        else:
            print("⚠ Среднее время превышает 300 мс (зависит от окружения)")
    else:
        print("Нет успешных запросов. Проверьте, что сервер запущен.")

if __name__ == "__main__":
    main()
