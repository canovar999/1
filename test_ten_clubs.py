#!/usr/bin/env python3
"""
Тест распознавания 10 Треф (T♣) - зеленая карта из PPPoker
"""

import cv2
import numpy as np

def create_ten_clubs_card():
    """Создает тестовую карту T♣ (10 Треф) как на изображении"""
    # Создаем белую карту 80x120 пикселей
    card = np.ones((120, 80, 3), dtype=np.uint8) * 255
    
    # Добавляем черную рамку
    cv2.rectangle(card, (2, 2), (77, 117), (0, 0, 0), 2)
    
    # Добавляем "10" в верхнем левом углу (зеленый текст)
    # В PPPoker 10 обозначается как "T" в коде, но отображается как "10"
    cv2.putText(card, '10', (5, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)  # Зеленый
    
    # Добавляем зеленый символ трефы (BGR формат: зеленый = (0, 255, 0))
    # Верхний левый символ трефы (упрощенный как кружок)
    cv2.circle(card, (12, 40), 8, (0, 255, 0), -1)  # Зеленый кружок
    
    # Большой центральный символ трефы (тоже упрощенно)
    cv2.circle(card, (40, 60), 15, (0, 255, 0), -1)  # Большой зеленый кружок
    
    # Добавляем еще несколько зеленых элементов для имитации трефовых символов
    cv2.circle(card, (25, 80), 8, (0, 255, 0), -1)
    cv2.circle(card, (55, 80), 8, (0, 255, 0), -1)
    
    return card

def test_ten_clubs_recognition():
    """Тестирует распознавание карты T♣"""
    try:
        from poker_bot.vision.image_processing_fixed import PPPokerImageProcessor, Card
        
        processor = PPPokerImageProcessor()
        
        # Создаем тестовую карту
        test_card = create_ten_clubs_card()
        
        print("🎴 Тестирование карты 10 Треф (T♣)")
        print("-" * 40)
        
        # Тестируем распознавание ранга
        detected_rank = processor.recognize_card_rank(test_card)
        print(f"🔍 Распознанный ранг: {detected_rank}")
        # Ожидаем 'T' (десятка) или '10' 
        rank_correct = detected_rank in ['T', '10']
        print(f"   Ожидался: T или 10 {'✅' if rank_correct else '❌'}")
        
        # Тестируем распознавание масти по цвету
        detected_suit = processor.recognize_card_suit(test_card)
        print(f"🎨 Распознанная масть: {detected_suit}")
        print(f"   Ожидалась: clubs {'✅' if detected_suit == 'clubs' else '❌'}")
        
        # Полное распознавание
        full_card = processor.recognize_card(test_card)
        if full_card:
            print(f"🃏 Полная карта: {full_card}")
            # Принимаем и T♣ и 10♣
            actual = str(full_card)
            expected_cards = ["T♣", "10♣"]
            card_correct = actual in expected_cards
            print(f"   Ожидалась: {' или '.join(expected_cards)} {'✅' if card_correct else '❌'}")
        else:
            print("❌ Карта не распознана полностью")
            card_correct = False
        
        # Тестируем цветовую детекцию отдельно
        print("\n🎨 Детализированная цветовая детекция:")
        h, w = test_card.shape[:2]
        suit_roi = test_card[h//4:h//2, 0:w//3]  # Область масти
        
        suit_by_color = processor._detect_suit_by_color(suit_roi)
        print(f"   Масть по цвету: {suit_by_color}")
        
        # Сохраняем тестовую карту для визуального контроля
        cv2.imwrite('test_ten_clubs.png', test_card)
        print(f"💾 Тестовая карта сохранена: test_ten_clubs.png")
        
        return detected_suit == 'clubs' and rank_correct
        
    except Exception as e:
        print(f"❌ Ошибка тестирования: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_green_color_detection():
    """Тестирует детекцию зеленого цвета для треф"""
    try:
        from poker_bot.vision.image_processing_fixed import PPPokerImageProcessor
        
        processor = PPPokerImageProcessor()
        
        # Создаем чисто зеленый образец
        green_sample = np.full((50, 50, 3), (0, 255, 0), dtype=np.uint8)  # Зеленый BGR
        
        detected_suit = processor._detect_suit_by_color(green_sample)
        print(f"🟢 Чистый зеленый цвет → {detected_suit}")
        print(f"   Ожидалась: clubs {'✅' if detected_suit == 'clubs' else '❌'}")
        
        return detected_suit == 'clubs'
        
    except Exception as e:
        print(f"❌ Ошибка зеленой цветовой детекции: {e}")
        return False

def test_both_cards():
    """Тестирует распознавание обеих карт: K♦ и T♣"""
    try:
        from poker_bot.vision.image_processing_fixed import PPPokerImageProcessor
        
        processor = PPPokerImageProcessor()
        
        print("🎯 ТЕСТИРОВАНИЕ ЦВЕТОВОЙ СХЕМЫ PPPOKER:")
        print("=" * 50)
        
        colors_and_suits = [
            ((0, 255, 0), 'clubs', '🟢 Зеленый → Трефы'),      # Зеленый
            ((255, 0, 0), 'diamonds', '🔵 Синий → Бубны'),     # Синий  
            ((0, 0, 255), 'hearts', '🔴 Красный → Червы'),     # Красный
            ((0, 0, 0), 'spades', '⚫ Черный → Пики')          # Черный
        ]
        
        all_correct = True
        
        for color_bgr, expected_suit, description in colors_and_suits:
            test_sample = np.full((50, 50, 3), color_bgr, dtype=np.uint8)
            detected = processor._detect_suit_by_color(test_sample)
            
            correct = detected == expected_suit
            status = '✅' if correct else '❌'
            print(f"{description}: {detected} {status}")
            
            if not correct:
                all_correct = False
        
        print(f"\n🎯 Цветовая схема: {'полностью работает' if all_correct else 'требует доработки'}")
        return all_correct
        
    except Exception as e:
        print(f"❌ Ошибка тестирования схемы: {e}")
        return False

def main():
    """Главная функция тестирования"""
    print("🧪 ТЕСТИРОВАНИЕ КАРТЫ 10 ТРЕФ (T♣)")
    print("=" * 50)
    
    results = []
    
    print("\n1️⃣ Тестирование цветовой схемы PPPoker:")
    results.append(test_both_cards())
    
    print("\n2️⃣ Тестирование зеленого цвета:")
    results.append(test_green_color_detection())
    
    print("\n3️⃣ Тестирование полного распознавания T♣:")  
    results.append(test_ten_clubs_recognition())
    
    print("\n" + "=" * 50)
    passed = sum(results)
    total = len(results)
    
    print(f"📊 РЕЗУЛЬТАТ: {passed}/{total} тестов пройдено")
    
    if passed == total:
        print("🎉 ОТЛИЧНО! Карта T♣ распознается правильно!")
        print("💡 Система готова для всех цветов PPPoker:")
        print("   🟢 Зеленый = Трефы (♣)")
        print("   🔵 Синий = Бубны (♦)")
        print("   🔴 Красный = Червы (♥)")  
        print("   ⚫ Черный = Пики (♠)")
    else:
        print("⚠️  Нужна дополнительная настройка цветов")
    
    return passed == total

if __name__ == "__main__":
    import sys
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n❌ Тестирование прервано")
        sys.exit(1)