#!/usr/bin/env python
# fix_placement.py - Исправление placement

from database import Database
from bitrix_client import BitrixClient
from config import Config
import sys

# ВАЖНО: ЗАМЕНИТЕ НА ВАШИ ДАННЫЕ
DOMAIN = "masrenifarm.bitrix24.ru"  # ← Ваш домен Bitrix24
BASE_URL = "https://starring-mercury-personal-worthy.trycloudflare.com"  # ← URL вашего Flask-сервера

def main():
    if DOMAIN == "ваш_портал.bitrix24.ru":
        print("❌ ОШИБКА: Отредактируйте DOMAIN и BASE_URL в скрипте!")
        sys.exit(1)

    db = Database(Config.DATABASE)

    # Проверка установки
    app_data = db.get_app(DOMAIN)
    if not app_data:
        print("❌ Приложение не установлено для домена:", DOMAIN)
        print("\nДоступные домены в БД:")
        # Показать все домены
        import sqlite3
        conn = sqlite3.connect(Config.DATABASE)
        cursor = conn.cursor()
        cursor.execute("SELECT domain FROM apps")
        domains = cursor.fetchall()
        for d in domains:
            print(f"  - {d[0]}")
        conn.close()
        return

    print(f"✅ Приложение найдено для {DOMAIN}")

    bitrix = BitrixClient(DOMAIN, db)

    # ШАГ 1: Удалить ВСЕ placement для CRM_DEAL_DETAIL_TAB
    print("\n🗑️ Удаление всех старых placement...")
    try:
        result = bitrix.call('placement.unbind', {
            'PLACEMENT': 'CRM_DEAL_DETAIL_TAB'
        })
        print(f"✅ Удалено: {result}")
    except Exception as e:
        print(f"⚠️ Ошибка при удалении (это нормально, если их не было): {e}")

    # ШАГ 2: Зарегистрировать новый placement
    print("\n📌 Регистрация нового placement...")

    # ПРАВИЛЬНЫЙ формат URL для placement
    handler_url = f"{BASE_URL}/?DEAL_ID=#deal_id#&DOMAIN={DOMAIN}"

    print(f"Handler URL: {handler_url}")

    try:
        result = bitrix.call('placement.bind', {
            'PLACEMENT': 'CRM_DEAL_DETAIL_TAB',
            'HANDLER': handler_url,
            'TITLE': 'Штрихкоды'
        })
        print(f"✅ Placement зарегистрирован!")
        print(f"Результат API: {result}")
    except Exception as e:
        print(f"❌ Ошибка регистрации: {e}")
        return

    # ШАГ 3: Проверка
    print("\n🔍 Проверка зарегистрированных placement...")
    try:
        placements = bitrix.call('placement.list')
        print(f"Всего placement: {len(placements)}")
        for p in placements:
            if 'CRM_DEAL_DETAIL_TAB' in p.get('PLACEMENT', ''):
                print(f"\n✓ Найден placement:")
                print(f"  - Title: {p.get('TITLE')}")
                print(f"  - Handler: {p.get('HANDLER')}")
                print(f"  - Placement: {p.get('PLACEMENT')}")
    except Exception as e:
        print(f"⚠️ Не удалось получить список: {e}")

    print("\n" + "="*60)
    print("✅ ГОТОВО!")
    print("="*60)
    print("\nТеперь:")
    print("1. Обновите страницу сделки в Bitrix24 (Ctrl+F5)")
    print("2. Откройте вкладку 'Штрихкоды'")
    print("3. Должен открыться интерфейс сканера")

if __name__ == '__main__':
    main()
