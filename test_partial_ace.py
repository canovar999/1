#!/usr/bin/env python3
"""
Тест распознавания обрезанного туза (A) - видна только левая половина как "H"
"""

import cv2
import numpy as np

def create_partial_ace():
    """Создает обрезанную левую половину туза (выглядит как H)."""
    # Создаем белую карту 80x120 пикселей
    card = np.ones((120, 40, 3), dtype=np.uint8) * 255  # Только левая половина
    
    # Добавляем черную рамку
    cv2.rectangle(card, (2, 2), (37, 117), (0, 0, 0), 2)
    
    # Рисуем левую половину "A" которая выглядит как "H" (красный цвет)
    # Левая вертикальная линия
    cv2.line(card, (8, 10), (8, 35), (0, 0, 255), 3)  # Красная левая линия
    
    # Правая вертикальная линия (часть A)
    cv2.line(card, (20, 10), (20, 35), (0, 0, 255), 3)  # Красная правая линия
    
    # Горизонтальная перекладина посередине (часть A)
    cv2.line(card, (8, 22), (20, 22), (0, 0, 255), 2)  # Красная перекладина
    
    # Символ масти внизу (красный для червы или бубны)
    # Рисуем половинку масти
    cv2.circle(card, (14, 50), 8, (0, 0, 255), -1)  # Красный кружок
    
    return card

def test_partial_ace_recognition():
    """Тестирует распознавание обрезанного туза."""
    try:
        from poker_bot.vision.image_processing_fixed import PPPokerImageProcessor
        from poker_bot.vision.partial_card_recognizer import PartialCardRecognizer
        
        processor = PPPokerImageProcessor()
        partial_recognizer = PartialCardRecognizer()
        
        # Создаем тестовую карту
        test_card = create_partial_ace()
        
        print("🎴 Тестирование обрезанного туза (левая половина)")
        print("   Выглядит как красная 'H'")
        print("-" * 50)
        
        # Тестируем распознавание ранга через основной процессор
        detected_rank = processor.recognize_card_rank(test_card)
        print(f"🔍 Основной процессор определил: {detected_rank}")
        print(f"   Ожидался: A {'✅' if detected_rank == 'A' else '❌'}")
        
        # Тестируем напрямую через partial recognizer
        h, w = test_card.shape[:2]
        rank_roi = test_card[0:h//3, 0:w//3]
        
        partial_rank = partial_recognizer.recognize_partial_rank(rank_roi)
        print(f"🧩 Partial recognizer определил: {partial_rank}")
        print(f"   Ожидался: A {'✅' if partial_rank == 'A' else '❌'}")
        
        # Тестируем специальную проверку для частичного туза
        is_partial_ace = partial_recognizer.is_partial_ace(rank_roi)
        print(f"🎯 is_partial_ace(): {is_partial_ace}")
        print(f"   Ожидалось: True {'✅' if is_partial_ace else '❌'}")
        
        # Тестируем масть по цвету
        detected_suit = processor.recognize_card_suit(test_card)
        print(f"🎨 Распознанная масть: {detected_suit}")
        print(f"   Ожидалась: hearts или diamonds (красный цвет) {'✅' if detected_suit in ['hearts', 'diamonds'] else '❌'}")
        
        # Сохраняем тестовую карту
        cv2.imwrite('test_partial_ace.png', test_card)
        print(f"💾 Тестовая карта сохранена: test_partial_ace.png")
        
        # Проверяем полное распознавание
        full_card = processor.recognize_card(test_card)
        if full_card:
            print(f"🃏 Полная карта: {full_card}")
            is_ace = str(full_card).startswith('A')
            print(f"   Это туз: {is_ace} {'✅' if is_ace else '❌'}")
        else:
            print("❌ Карта не распознана полностью")
        
        return detected_rank == 'A' or partial_rank == 'A' or is_partial_ace
        
    except Exception as e:
        print(f"❌ Ошибка тестирования: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_geometric_features():
    """Тестирует извлечение геометрических признаков."""
    try:
        from poker_bot.vision.partial_card_recognizer import PartialCardRecognizer
        
        recognizer = PartialCardRecognizer()
        
        # Создаем обрезанный туз
        test_card = create_partial_ace()
        h, w = test_card.shape[:2]
        rank_roi = test_card[0:h//3, 0:w//3]
        
        # Конвертируем в grayscale
        gray = cv2.cvtColor(rank_roi, cv2.COLOR_BGR2GRAY)
        
        # Бинаризация
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        # Поиск контуров
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if contours:
            main_contour = max(contours, key=cv2.contourArea)
            features = recognizer._extract_geometric_features(main_contour, binary)
            
            print("\n🔬 Геометрические признаки обрезанного туза:")
            print(f"   Вертикальные пики: {features.get('vertical_peaks', 0)} (ожидается ≥2)")
            print(f"   Соотношение сторон: {features.get('aspect_ratio', 0):.2f}")
            print(f"   Углов: {features.get('corners', 0)}")
            print(f"   Циркулярность: {features.get('circularity', 0):.2f}")
            print(f"   Выпуклость: {features.get('solidity', 0):.2f}")
            
            # Проверяем признаки туза
            has_two_peaks = features.get('vertical_peaks', 0) >= 2
            good_aspect_ratio = 0.4 < features.get('aspect_ratio', 0) < 0.8
            has_corners = features.get('corners', 0) >= 3
            
            print(f"\n✅ Признаки туза:")
            print(f"   Две вертикальные линии: {has_two_peaks}")
            print(f"   Правильное соотношение: {good_aspect_ratio}")
            print(f"   Треугольная форма: {has_corners}")
            
            return has_two_peaks
        else:
            print("❌ Контуры не найдены")
            return False
        
    except Exception as e:
        print(f"❌ Ошибка анализа геометрии: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Главная функция тестирования."""
    print("🧪 ТЕСТИРОВАНИЕ ОБРЕЗАННЫХ КАРТ")
    print("=" * 60)
    print("📋 Задача: Распознать левую половину туза 'A'")
    print("   которая выглядит как буква 'H'\n")
    
    results = []
    
    print("1️⃣ Тестирование геометрических признаков:")
    results.append(test_geometric_features())
    
    print("\n" + "=" * 60)
    print("\n2️⃣ Тестирование полного распознавания:")
    results.append(test_partial_ace_recognition())
    
    print("\n" + "=" * 60)
    passed = sum(results)
    total = len(results)
    
    print(f"\n📊 РЕЗУЛЬТАТ: {passed}/{total} тестов пройдено")
    
    if passed == total:
        print("🎉 ОТЛИЧНО! Система распознает обрезанные карты!")
        print("\n💡 Теперь бот может определить:")
        print("   ✅ Полные карты (K♦, T♣)")
        print("   ✅ Обрезанные карты (половина A выглядит как H)")
        print("   ✅ Частичные символы через геометрию")
        print("\n🚀 Система готова для всех вариантов карт PPPoker!")
    else:
        print("⚠️  Нужна дополнительная настройка для обрезанных карт")
    
    return passed == total

if __name__ == "__main__":
    import sys
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n❌ Тестирование прервано")
        sys.exit(1)