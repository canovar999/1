#!/usr/bin/env python3
"""
Тест распознавания живой карты из PPPoker
"""

import cv2
import numpy as np

def create_test_card():
    """Создает тестовую карту K♦ (Король Бубен) как на изображении"""
    # Создаем белую карту 80x120 пикселей
    card = np.ones((120, 80, 3), dtype=np.uint8) * 255
    
    # Добавляем черную рамку
    cv2.rectangle(card, (2, 2), (77, 117), (0, 0, 0), 2)
    
    # Добавляем "K" в верхнем левом углу (черный текст)
    cv2.putText(card, 'K', (8, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    
    # Добавляем синий ромб для бубен (BGR формат: синий = (255, 0, 0))
    # Верхний левый ромб
    diamond_points = np.array([
        [12, 35],   # верх
        [20, 45],   # право  
        [12, 55],   # низ
        [4, 45]     # лево
    ])
    cv2.fillPoly(card, [diamond_points], (255, 0, 0))  # Синий цвет
    
    # Большой центральный ромб  
    big_diamond = np.array([
        [40, 35],   # верх
        [55, 60],   # право
        [40, 85],   # низ
        [25, 60]    # лево
    ])
    cv2.fillPoly(card, [big_diamond], (255, 0, 0))  # Синий цвет
    
    return card

def test_card_recognition():
    """Тестирует распознавание карты K♦"""
    try:
        from poker_bot.vision.image_processing_fixed import PPPokerImageProcessor, Card
        
        processor = PPPokerImageProcessor()
        
        # Создаем тестовую карту
        test_card = create_test_card()
        
        print("🎴 Тестирование карты Король Бубен (K♦)")
        print("-" * 40)
        
        # Тестируем распознавание ранга
        detected_rank = processor.recognize_card_rank(test_card)
        print(f"🔍 Распознанный ранг: {detected_rank}")
        print(f"   Ожидался: K {'✅' if detected_rank == 'K' else '❌'}")
        
        # Тестируем распознавание масти по цвету
        detected_suit = processor.recognize_card_suit(test_card)
        print(f"🎨 Распознанная масть: {detected_suit}")
        print(f"   Ожидалась: diamonds {'✅' if detected_suit == 'diamonds' else '❌'}")
        
        # Полное распознавание
        full_card = processor.recognize_card(test_card)
        if full_card:
            print(f"🃏 Полная карта: {full_card}")
            expected = "K♦"
            actual = str(full_card)
            print(f"   Ожидалась: {expected} {'✅' if actual == expected else '❌'}")
        else:
            print("❌ Карта не распознана полностью")
        
        # Тестируем цветовую детекцию отдельно
        print("\n🎨 Детализированная цветовая детекция:")
        h, w = test_card.shape[:2]
        suit_roi = test_card[h//4:h//2, 0:w//3]  # Область масти
        
        suit_by_color = processor._detect_suit_by_color(suit_roi)
        print(f"   Масть по цвету: {suit_by_color}")
        
        # Сохраняем тестовую карту для визуального контроля
        cv2.imwrite('test_king_diamonds.png', test_card)
        print(f"💾 Тестовая карта сохранена: test_king_diamonds.png")
        
        return full_card is not None and str(full_card) == "K♦"
        
    except Exception as e:
        print(f"❌ Ошибка тестирования: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_color_detection_only():
    """Тестирует только цветовую детекцию синего цвета"""
    try:
        from poker_bot.vision.image_processing_fixed import PPPokerImageProcessor
        
        processor = PPPokerImageProcessor()
        
        # Создаем чисто синий образец
        blue_sample = np.full((50, 50, 3), (255, 0, 0), dtype=np.uint8)  # Синий BGR
        
        detected_suit = processor._detect_suit_by_color(blue_sample)
        print(f"🔵 Чистый синий цвет → {detected_suit}")
        print(f"   Ожидалась: diamonds {'✅' if detected_suit == 'diamonds' else '❌'}")
        
        return detected_suit == 'diamonds'
        
    except Exception as e:
        print(f"❌ Ошибка цветовой детекции: {e}")
        return False

def main():
    """Главная функция тестирования"""
    print("🧪 ТЕСТИРОВАНИЕ ЖИВОЙ КАРТЫ PPPoker")
    print("=" * 50)
    
    results = []
    
    print("\n1️⃣ Тестирование цветовой детекции:")
    results.append(test_color_detection_only())
    
    print("\n2️⃣ Тестирование полного распознавания:")  
    results.append(test_card_recognition())
    
    print("\n" + "=" * 50)
    passed = sum(results)
    total = len(results)
    
    print(f"📊 РЕЗУЛЬТАТ: {passed}/{total} тестов пройдено")
    
    if passed == total:
        print("🎉 СИСТЕМА РАБОТАЕТ! Карта K♦ распознана правильно!")
        print("💡 Готово для тестирования на реальном PPPoker!")
    else:
        print("⚠️  Нужна дополнительная настройка распознавания")
    
    return passed == total

if __name__ == "__main__":
    import sys
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n❌ Тестирование прервано")
        sys.exit(1)