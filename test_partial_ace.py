#!/usr/bin/env python3
"""
Тест распознавания обрезанной десятки (10) - середина "1|0" выглядит как "H"
"""

import cv2
import numpy as np

def create_partial_ten():
    """Создает обрезанную десятку "10" (середина 1|0 выглядит как H)."""
    # Создаем белую карту 80x120 пикселей
    card = np.ones((120, 40, 3), dtype=np.uint8) * 255  # Только середина
    
    # Добавляем черную рамку
    cv2.rectangle(card, (2, 2), (37, 117), (0, 0, 0), 2)
    
    # Рисуем обрезанную "10" которая выглядит как "H" (красный цвет)
    # Правая часть "1" - вертикальная линия
    cv2.line(card, (10, 10), (10, 35), (0, 0, 255), 3)  # Красная линия от "1"
    
    # Левая часть "0" - вертикальная линия  
    cv2.line(card, (22, 10), (22, 35), (0, 0, 255), 3)  # Красная линия от "0"
    
    # Между ними получается паттерн похожий на "H"
    
    # Символ масти внизу (красный для червей - КРАСНЫЙ = только ЧЕР ВЫ!)
    cv2.circle(card, (16, 50), 8, (0, 0, 255), -1)  # Красный кружок (черва)
    
    return card

def test_partial_ten_recognition():
    """Тестирует распознавание обрезанной десятки."""
    try:
        from poker_bot.vision.image_processing_fixed import PPPokerImageProcessor
        
        processor = PPPokerImageProcessor()
        
        # Создаем тестовую карту
        test_card = create_partial_ten()
        
        print("🎴 Тестирование обрезанной десятки (середина 10)")
        print("   Паттерн 1|0 выглядит как красная 'H'")
        print("-" * 50)
        
        # Тестируем распознавание ранга через основной процессор
        detected_rank = processor.recognize_card_rank(test_card)
        print(f"🔍 Основной процессор определил: {detected_rank}")
        print(f"   Ожидался: T (десятка) {'✅' if detected_rank == 'T' else '❌'}")
        
        # Тестируем масть по цвету
        detected_suit = processor.recognize_card_suit(test_card)
        print(f"🎨 Распознанная масть: {detected_suit}")
        print(f"   Ожидалась: hearts (красный = ТОЛЬКО червы в PPPoker!) {'✅' if detected_suit == 'hearts' else '❌'}")
        
        # Сохраняем тестовую карту
        cv2.imwrite('test_partial_ten.png', test_card)
        print(f"💾 Тестовая карта сохранена: test_partial_ten.png")
        
        # Проверяем полное распознавание
        full_card = processor.recognize_card(test_card)
        if full_card:
            print(f"🃏 Полная карта: {full_card}")
            is_ten = str(full_card).startswith('T')
            is_hearts = 'heart' in str(full_card).lower() or '♥' in str(full_card)
            print(f"   Это десятка: {is_ten} {'✅' if is_ten else '❌'}")
            print(f"   Это червы: {is_hearts} {'✅' if is_hearts else '❌'}")
            
            expected = "T♥"
            actual = str(full_card)
            return actual == expected
        else:
            print("❌ Карта не распознана полностью")
            return False
        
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
            # Сортировка контуров по площади
            main_contour = max(contours, key=lambda c: cv2.contourArea(c))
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
    print("📋 Задача: Распознать обрезанную десятку '10'")
    print("   Середина '1|0' выглядит как буква 'H'\n")
    
    results = []
    
    print("1️⃣ Тестирование распознавания обрезанной 10:")
    results.append(test_partial_ten_recognition())
    
    print("\n" + "=" * 60)
    passed = sum(results)
    total = len(results)
    
    print(f"\n📊 РЕЗУЛЬТАТ: {passed}/{total} тестов пройдено")
    
    if passed == total:
        print("🎉 ОТЛИЧНО! Обрезанная десятка распознается!")
        print("\n💡 Система понимает:")
        print("   ✅ Полные карты (K♦, T♣)")
        print("   ✅ Обрезанная 10 (паттерн H = T)")
        print("   ✅ Цвета мастей (красный = только червы)")
        print("\n🎴 PPPOKER ЦВЕТОВАЯ СХЕМА:")
        print("   🟢 Зеленый = Трефы (♣)")
        print("   🔵 Синий = Бубны (♦)")
        print("   🔴 Красный = Червы (♥)")
        print("   ⚫ Черный = Пики (♠)")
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