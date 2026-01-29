# barcode_parser.py

def parse_barcode(barcode):
    """
    Парсинг штрихкода

    Возвращает:
    {
        "type": "normal" | "weight",
        "search_value": "4607034179021" | "00023",
        "quantity": 1.0 | 1.144
    }
    """

    barcode = barcode.strip()

    # Проверка весового штрихкода
    # Условие: длина 13 символов И начинается с "20"
    if len(barcode) == 13 and barcode.startswith("20"):
        # Весовой штрихкод
        # Формат: 20 [00023] [1144] [9]
        #         ^  ^код^   ^вес^ ^контр.сумма^

        code = barcode[2:7]           # Символы 3-7 (индексы 2:7)
        weight_raw = barcode[7:12]    # Символы 8-12 (индексы 7:12)

        # Преобразование веса: граммы → килограммы
        try:
            weight_grams = int(weight_raw)
            weight_kg = weight_grams / 1000.0
        except ValueError:
            # Если не удалось распарсить вес
            return {
                "type": "error",
                "error": "Неверный формат весового штрихкода"
            }

        return {
            "type": "weight",
            "search_value": code,
            "quantity": weight_kg
        }
    else:
        # Обычный штрихкод
        return {
            "type": "normal",
            "search_value": barcode,
            "quantity": 1.0
        }
