# delete_placements_correct.py
from database import Database
from bitrix_client import BitrixClient
from config import Config

db = Database(Config.DATABASE)
domain = "masrenifarm.bitrix24.ru"  # Твой домен

try:
    bitrix = BitrixClient(domain, db)

    print("=" * 70)
    print("ПОЛУЧЕНИЕ ЗАРЕГИСТРИРОВАННЫХ PLACEMENTS")
    print("=" * 70)

    # ПРАВИЛЬНЫЙ МЕТОД: placement.get (без параметров возвращает все)
    placements = bitrix.call('placement.get')

    # ОТЛАДКА
    print(f"\nТип ответа: {type(placements)}")
    print(f"Количество: {len(placements) if isinstance(placements, (list, dict)) else 'N/A'}")

    # Если это список
    if isinstance(placements, list):
        print(f"\nВсего placements: {len(placements)}")

        if not placements:
            print("\n❌ Нет зарегистрированных placements")
            print("\nВозможные причины:")
            print("1. Placements не были зарегистрированы при установке")
            print("2. Приложение было удалено")
            print("\nЧтобы зарегистрировать placement, откройте:")
            print(f"http://localhost:5000/fix-placement?domain={domain}")
            exit()

        # Показать все placements
        print("\nВСЕ ЗАРЕГИСТРИРОВАННЫЕ PLACEMENTS:")
        for i, p in enumerate(placements, 1):
            print(f"\n{i}. Тип: {p.get('placement')}")
            print(f"   Название: {p.get('title')}")
            print(f"   Handler: {p.get('handler')}")

        # Найти вкладки в сделках
        deal_placements = [p for p in placements if p.get('placement') == 'CRM_DEAL_DETAIL_TAB']

        if not deal_placements:
            print("\n" + "=" * 70)
            print("❌ НЕТ ВКЛАДОК В СДЕЛКАХ")
            print("=" * 70)
            print("\nЗарегистрированы другие типы placement, но НЕ вкладки.")
            exit()

        print("\n" + "=" * 70)
        print(f"НАЙДЕНО ВКЛАДОК В СДЕЛКАХ: {len(deal_placements)}")
        print("=" * 70)

        for i, p in enumerate(deal_placements, 1):
            print(f"\n{i}. Название: {p.get('title')}")
            print(f"   Handler: {p.get('handler')}")

        # Подтверждение удаления
        print("\n" + "=" * 70)
        print("⚠️ ВНИМАНИЕ!")
        print("=" * 70)
        print(f"Будут удалены ВСЕ {len(deal_placements)} вкладок в сделках")
        print()

        confirmation = input("Введите 'ДА' для удаления: ")

        if confirmation.upper() != 'ДА':
            print("❌ Отменено")
            exit()

        # УДАЛЕНИЕ
        print("\n" + "=" * 70)
        print("УДАЛЕНИЕ")
        print("=" * 70)

        result = bitrix.call('placement.unbind', {
            'PLACEMENT': 'CRM_DEAL_DETAIL_TAB'
        })

        print("\n✅ ВСЕ ВКЛАДКИ УДАЛЕНЫ!")
        print(f"Результат: {result}")

        print("\n" + "=" * 70)
        print("ГОТОВО!")
        print("=" * 70)
        print("\nТеперь:")
        print("1. Откройте любую сделку в Bitrix24")
        print("2. Нажмите Ctrl+Shift+R (жёсткое обновление)")
        print("3. Вкладки 'Штрихкоды' должны исчезнуть")

    elif isinstance(placements, dict):
        print("\nОтвет в формате словаря:")
        for key, value in placements.items():
            print(f"{key}: {value}")
    else:
        print(f"\n❌ Неожиданный формат: {placements}")

except Exception as e:
    print("\n❌ ОШИБКА:", e)
    import traceback
    traceback.print_exc()
